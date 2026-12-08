# session_extract.py
from __future__ import annotations

import json
import threading
import time
from typing import Any

try:
    import webview
except ImportError:
    webview = None


def extract_discord_token_from_webview(window) -> dict[str, str]:
    """يسحب Authorization token والبصمة الحقيقية من Discord Web."""
    if not window:
        return {}

    js = r"""
    (function () {
        function looksLikeToken(v) {
            if (!v || typeof v !== 'string') return false;
            v = v.replace(/^"|"$/g, '').trim();
            if (v.length < 40) return false;
            if (v.startsWith('{') || v.startsWith('[')) return false;
            if (v.includes('locale') || v.includes(' ')) return false;
            if (v.startsWith('mfa.') || v.includes('.')) return true;
            return /^[A-Za-z0-9._-]+$/.test(v);
        }

        try {
            let token = null;
            let sp = null;

            // 1) محاولة سحب البصمة من LocalStorage (ديسكورد يخزنها تحت مفتاح SP)
            try {
                sp = localStorage.getItem('SP');
            } catch (_) {}

            // 2) webpack getToken
            try {
                const chunk = webpackChunkdiscord_app;
                const req = chunk.push([[Math.random()], {}, (r) => r]);
                chunk.pop();
                for (const id in req.c) {
                    try {
                        const m = req.c[id] && req.c[id].exports;
                        if (!m) continue;
                        const cand =
                            (m.default && m.default.getToken && m.default.getToken()) ||
                            (m.getToken && m.getToken()) ||
                            null;
                        if (looksLikeToken(cand)) {
                            token = String(cand).replace(/^"|"$/g, '');
                            break;
                        }
                    } catch (_) {}
                }
            } catch (_) {}

            // 3) localStorage carefully
            if (!token) {
                try {
                    for (let i = 0; i < localStorage.length; i++) {
                        const key = localStorage.key(i) || '';
                        const val = localStorage.getItem(key) || '';
                        if (!val) continue;
                        if (val.trim().startsWith('{') || val.trim().startsWith('[')) continue;
                        if (looksLikeToken(val)) {
                            token = val.replace(/^"|"$/g, '');
                            break;
                        }
                    }
                } catch (_) {}
            }

            // 4) scan webpack exports text
            if (!token) {
                try {
                    const chunk = webpackChunkdiscord_app;
                    const req = chunk.push([[Math.random()], {}, (r) => r]);
                    chunk.pop();
                    for (const id in req.c) {
                        try {
                            const exp = req.c[id] && req.c[id].exports;
                            if (!exp) continue;
                            const raw = JSON.stringify(exp);
                            const match = raw && raw.match(/"(mfa\.[A-Za-z0-9_-]+|[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,})"/);
                            if (match && looksLikeToken(match[1])) {
                                token = match[1];
                                break;
                            }
                        } catch (_) {}
                    }
                } catch (_) {}
            }

            return JSON.stringify({
                authorization: token || "",
                cookie: document.cookie || "",
                super_properties: sp || ""
            });
        } catch (e) {
            return JSON.stringify({ authorization: "", cookie: "", super_properties: "", error: String(e) });
        }
    })();
    """

    try:
        raw = window.evaluate_js(js)
        if not raw:
            return {}
        data = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(data, dict):
            return {}
        auth = str(data.get("authorization") or "").strip().replace('"', "")
        if not auth or auth.startswith("{") or "locale" in auth:
            return {
                "authorization": "", 
                "cookie": str(data.get("cookie") or "").strip(),
                "super_properties": str(data.get("super_properties") or "").strip()
            }
        return {
            "authorization": auth,
            "cookie": str(data.get("cookie") or "").strip(),
            "super_properties": str(data.get("super_properties") or "").strip(),
        }
    except Exception:
        return {}


def open_discord_web_for_token(timeout_seconds: int = 180) -> dict[str, str]:
    """يفتح Discord Web ويسحب التوكن والبصمة بعد تسجيل الدخول."""
    if not webview:
        raise RuntimeError("pywebview is required")

    result: dict[str, str] = {}
    done = threading.Event()

    def try_extract(window: Any) -> None:
        print("[extract] started, waiting for Discord login/session...")
        for i in range(max(1, timeout_seconds // 2)):
            if done.is_set():
                return
            data = extract_discord_token_from_webview(window)
            auth = (data.get("authorization") or "").strip()
            if auth:
                print("[extract] token candidate found:", auth[:20] + "...")
                result.update(data)
                done.set()
                try:
                    window.destroy()
                except Exception:
                    pass
                return
            if i % 5 == 0:
                print(f"[extract] still waiting... ({i * 2}s)")
            time.sleep(2)

        print("[extract] timeout, no valid session found; closing login window")
        done.set()
        try:
            window.destroy()
        except Exception:
            pass

    def on_loaded() -> None:
        wins = list(getattr(webview, "windows", []) or [])
        if not wins:
            return
        threading.Thread(target=try_extract, args=(wins[-1],), daemon=True).start()

    webview.create_window(
        "Discord Login — SB3 Badge",
        "https://discord.com/app",
        width=1100,
        height=750,
        text_select=True,
    )

    wins = list(getattr(webview, "windows", []) or [])
    if not wins:
        raise RuntimeError("Discord login window could not be created")
    window = wins[-1]
    window.events.loaded += on_loaded

    def close_on_timeout() -> None:
        if done.is_set():
            return
        print("[extract] timeout before a session was found; closing login window")
        done.set()
        try:
            window.destroy()
        except Exception:
            pass

    timer = threading.Timer(max(1, timeout_seconds), close_on_timeout)
    timer.daemon = True
    timer.start()
    try:
        webview.start(debug=False)
    finally:
        timer.cancel()
    return result
