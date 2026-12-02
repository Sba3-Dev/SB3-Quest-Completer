# science_session.py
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
    """
    يسحب Authorization + cookie من جلسة Discord Web المفتوحة في WebView.
    """
    if not window:
        return {}

    js = r"""
    (function () {
        try {
            let token = null;

            // محاولة من webpack modules
            try {
                const req = webpackChunkdiscord_app.push([[Math.random()], {}, (r) => r]);
                webpackChunkdiscord_app.pop();
                for (const id in req.c) {
                    const m = req.c[id]?.exports;
                    if (!m) continue;
                    try {
                        if (m?.default?.getToken) { token = m.default.getToken(); break; }
                        if (m?.getToken) { token = m.getToken(); break; }
                    } catch (_) {}
                }
            } catch (_) {}

            // احتياطي من localStorage
            if (!token) {
                for (let i = 0; i < localStorage.length; i++) {
                    const key = localStorage.key(i);
                    if (key && (key.includes("token") || key.includes("Token"))) {
                        const val = localStorage.getItem(key);
                        if (val && val.length > 30) {
                            token = val.replace(/^"|"$/g, "");
                            break;
                        }
                    }
                }
            }

            return JSON.stringify({
                authorization: token || "",
                cookie: document.cookie || ""
            });
        } catch (e) {
            return JSON.stringify({ authorization: "", cookie: "", error: String(e) });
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
        return {
            "authorization": str(data.get("authorization") or "").strip(),
            "cookie": str(data.get("cookie") or "").strip(),
        }
    except Exception:
        return {}


def open_discord_web_for_token(timeout_seconds: int = 180) -> dict[str, str]:
    """
    يفتح نافذة Discord Web، ينتظر تسجيل الدخول، ثم يرجع التوكن.
    ملاحظة: لأن عندك webview.start() شغال أصلاً للواجهة الرئيسية،
    هالدالة تفترض إنك بتناديها وأنت داخل نفس الـ event loop
    أو تفتح نافذة إضافية.
    """
    if not webview:
        raise RuntimeError("pywebview is required")

    result: dict[str, str] = {}
    done = threading.Event()

    def try_extract(window):
        for _ in range(max(1, timeout_seconds // 2)):
            if done.is_set():
                return
            data = extract_discord_token_from_webview(window)
            if data.get("authorization"):
                result.update(data)
                done.set()
                try:
                    window.destroy()
                except Exception:
                    pass
                return
            time.sleep(2)

    def on_loaded():
        # نأخذ أول نافذة متاحة (أو النافذة اللي انفتحت)
        wins = list(getattr(webview, "windows", []) or [])
        if not wins:
            return
        threading.Thread(target=try_extract, args=(wins[-1],), daemon=True).start()

    window = webview.create_window(
        "Discord Login — SB3 Badge",
        "https://discord.com/app",
        width=1100,
        height=750,
        text_select=True,
    )
    window.events.loaded += on_loaded

    # مهم: لا تستدعي webview.start() هنا إذا الواجهة الرئيسية شغالة.
    # إذا تبي تجربة سريعة منفصلة تقدر تسوي:
    # webview.start(debug=False)
    # لكن داخل التطبيق الحقيقي بنربطها من الـ Bridge.

    done.wait(timeout=timeout_seconds)
    return result
