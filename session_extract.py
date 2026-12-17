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
    """Extract authorization token, real Super Properties, fingerprint, and user info."""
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
            let fingerprint = null;
            let user = null;

            // 1) Extract real SP and User from webpackChunkdiscord_app
            try {
                const chunk = webpackChunkdiscord_app;
                const req = chunk.push([[Math.random()], {}, (r) => r]);
                chunk.pop();
                for (const id in req.c) {
                    try {
                        const m = req.c[id] && req.c[id].exports;
                        if (!m) continue;

                        // Real Super Properties Base64
                        if (!sp) {
                            const spFn =
                                (m.default && typeof m.default.getSuperPropertiesBase64 === 'function' && m.default.getSuperPropertiesBase64) ||
                                (typeof m.getSuperPropertiesBase64 === 'function' && m.getSuperPropertiesBase64) ||
                                null;
                            if (spFn) {
                                const val = spFn();
                                if (val && typeof val === 'string' && val.length > 20) {
                                    sp = val;
                                }
                            }
                        }

                        // Fingerprint if available
                        if (!fingerprint) {
                            const fpFn =
                                (m.default && typeof m.default.getFingerprint === 'function' && m.default.getFingerprint) ||
                                (typeof m.getFingerprint === 'function' && m.getFingerprint) ||
                                null;
                            if (fpFn) {
                                const val = fpFn();
                                if (val && typeof val === 'string' && val.length > 10) {
                                    fingerprint = val;
                                }
                            }
                        }

                        // Current User from store
                        if (!user) {
                            const uFn =
                                (m.default && typeof m.default.getCurrentUser === 'function' && m.default.getCurrentUser) ||
                                (typeof m.getCurrentUser === 'function' && m.getCurrentUser) ||
                                null;
                            if (uFn) {
                                const u = uFn();
                                if (u && u.id) {
                                    user = {
                                        id: String(u.id),
                                        username: u.username || "",
                                        global_name: u.global_name || "",
                                        avatar: u.avatar || ""
                                    };
                                }
                            }
                        }

                        // Token from webpack
                        if (!token) {
                            const cand =
                                (m.default && m.default.getToken && m.default.getToken()) ||
                                (m.getToken && m.getToken()) ||
                                null;
                            if (looksLikeToken(cand)) {
                                token = String(cand).replace(/^"|"$/g, '');
                            }
                        }
                    } catch (_) {}
                }
            } catch (_) {}

            // 2) Fallbacks for SP / Fingerprint / Token
            if (!sp) {
                try { sp = localStorage.getItem('SP'); } catch (_) {}
            }
            if (!fingerprint) {
                try { fingerprint = localStorage.getItem('fingerprint'); } catch (_) {}
            }
            if (!fingerprint) {
                try {
                    fingerprint = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
                        const r = Math.random() * 16 | 0;
                        const v = c === 'x' ? r : (r & 0x3 | 0x8);
                        return v.toString(16);
                    });
                } catch (_) {}
            }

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

            return JSON.stringify({
                authorization: token || "",
                cookie: document.cookie || "",
                super_properties: sp || "",
                fingerprint: fingerprint || "",
                user: user || null
            });
        } catch (e) {
            return JSON.stringify({
                authorization: "",
                cookie: "",
                super_properties: "",
                fingerprint: "",
                user: null,
                error: String(e)
            });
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
        user = data.get("user") if isinstance(data.get("user"), dict) else None
        if not auth or auth.startswith("{") or "locale" in auth:
            return {
                "authorization": "",
                "cookie": str(data.get("cookie") or "").strip(),
                "super_properties": str(data.get("super_properties") or "").strip(),
                "fingerprint": str(data.get("fingerprint") or "").strip(),
                "user": user,
            }
        return {
            "authorization": auth,
            "cookie": str(data.get("cookie") or "").strip(),
            "super_properties": str(data.get("super_properties") or "").strip(),
            "fingerprint": str(data.get("fingerprint") or "").strip(),
            "user": user,
        }
    except Exception:
        return {}


def open_discord_web_for_token(timeout_seconds: int = 180) -> dict[str, Any]:
    """Open Discord Web and extract session data after login."""
    if not webview:
        raise RuntimeError("pywebview is required")

    result: dict[str, Any] = {}
    done = threading.Event()

    def try_extract(window: Any) -> None:
        print("[extract] started, waiting for Discord login/session...")
        for i in range(max(1, timeout_seconds // 2)):
            if done.is_set():
                return
            data = extract_discord_token_from_webview(window)
            auth = (data.get("authorization") or "").strip()
            if auth:
                time.sleep(2)
                data2 = extract_discord_token_from_webview(window)
                if (data2.get("super_properties") or "") and (data2.get("fingerprint") or ""):
                    data = data2
                else:
                    for k in ("super_properties", "fingerprint", "cookie", "user"):
                        if not data.get(k) and data2.get(k):
                            data[k] = data2[k]
                    if len(data2.get("super_properties") or "") > len(data.get("super_properties") or ""):
                        data["super_properties"] = data2["super_properties"]
                    if len(data2.get("fingerprint") or "") > len(data.get("fingerprint") or ""):
                        data["fingerprint"] = data2["fingerprint"]
                print(
                    f"[extract] token OK. "
                    f"SP={len(data.get('super_properties',''))} "
                    f"FP={len(data.get('fingerprint',''))} "
                    f"cookie={len(data.get('cookie',''))}"
                )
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
