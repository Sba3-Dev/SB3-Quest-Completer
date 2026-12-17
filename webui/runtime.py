"""Optional pywebview runtime for the HTML dashboard."""
from __future__ import annotations
import multiprocessing as mp
import os
import hashlib
import json
import shutil
import subprocess
import sys
import threading
import tempfile
import time
import webbrowser
from pathlib import Path
from typing import Any

BADGE_VARIETY_GAMES_PER_SECOND = 10.0
BADGE_TIME_HOURS_PER_SECOND = 41.67  # 5000 hours -> ~120 seconds (2 minutes)
BADGE_TIME_HOURS_PER_BATCH = 8
BADGE_VARIETY_BATCH_SIZE = 10
BADGE_VARIETY_MAX_GAMES = 100

try:
    import requests
except ImportError:
    requests = None
try:
    import webview
except ImportError:
    webview = None
try:
    import pystray
    from PIL import Image
except ImportError:
    pystray = None
    Image = None

from .bridge import WebUiBridge


def _version_tuple(value: Any) -> tuple[int, ...]:
    parts = []
    for part in str(value or "0").strip().lstrip("vV").split("."):
        digits = "".join(c for c in part if c.isdigit())
        parts.append(int(digits or 0))
    return tuple(parts or [0])


def _normalize_badge_sections(raw_sections: Any) -> list[dict[str, Any]]:
    valid_sections: list[dict[str, Any]] = []
    if not isinstance(raw_sections, list):
        return valid_sections
    for section in raw_sections:
        if not isinstance(section, dict):
            continue
        stype = section.get("type")
        value = section.get("value")
        if stype in ("variety", "time"):
            if isinstance(value, bool):
                continue
            if isinstance(value, int):
                amount = value
            elif isinstance(value, str) and value.strip().isascii() and value.strip().isdigit():
                amount = int(value.strip())
            else:
                continue
            if amount >= 1:
                try:
                    earned = max(0, int(section.get("earned") or 0))
                except (TypeError, ValueError):
                    earned = 0
                valid_sections.append({"type": stype, "value": amount, "earned": earned})
        elif stype == "hypesquad" and value in ("Bravery", "Brilliance", "Balance"):
            valid_sections.append({"type": stype, "value": value})
    return valid_sections


def _badge_workload_plan(
    sections: list[dict[str, Any]], games_count: int, playtime_games_count: int | None = None
) -> list[dict[str, Any]]:
    planned = []
    playtime_games_count = games_count if playtime_games_count is None else max(0, playtime_games_count)
    for section in sections:
        stype = section["type"]
        value = section["value"]
        if stype == "hypesquad":
            requested, goal, target, earned, unit = 1, 1, 1, 0, "badge"
            batches, seconds = 1, 2.0
        elif stype == "variety":
            goal = int(value)
            earned = max(0, int(section.get("earned") or 0))
            requested = goal - earned if earned < goal else goal
            target, unit = min(max(0, games_count), requested, BADGE_VARIETY_MAX_GAMES), "games"
            batches = max(1, (target + BADGE_VARIETY_BATCH_SIZE - 1) // BADGE_VARIETY_BATCH_SIZE)
            seconds = target / BADGE_VARIETY_GAMES_PER_SECOND
        else:
            goal = max(0, int(value))
            earned = max(0, int(section.get("earned") or 0))
            requested = goal - earned if earned < goal else goal
            target, unit = requested, "hrs"
            batches = max(1, (target + BADGE_TIME_HOURS_PER_BATCH - 1) // BADGE_TIME_HOURS_PER_BATCH)
            seconds = target / BADGE_TIME_HOURS_PER_SECOND
        planned.append((seconds, {
            "type": stype,
            "value": value,
            "goal": goal,
            "earned": earned,
            "requested": requested,
            "target": target,
            "executable": target,
            "unit": unit,
            "batches": batches,
            "estimated_seconds": round(seconds, 1),
        }))
    planned.sort(key=lambda item: item[0])
    return [item[1] for item in planned]


def _module():
    import mina
    return mina


def _discord_web_login_worker(session_file: str) -> None:
    import json as _json
    from pathlib import Path as _Path
    try:
        from session_extract import open_discord_web_for_token
        session = open_discord_web_for_token(timeout_seconds=150)
        auth = (session.get("authorization") or "").strip() if session else ""
        if not auth:
            result = {"ok": False, "error": "empty_token"}
        else:
            result = {"ok": True, "session": session}
    except Exception as e:
        import traceback
        result = {"ok": False, "error": str(e), "trace": traceback.format_exc()}
    try:
        _Path(session_file).write_text(_json.dumps(result), encoding="utf-8")
    except Exception:
        pass


def _lower_subprocess_priority(pid: int) -> None:
    if os.name != "nt":
        return
    try:
        import ctypes
        PROCESS_SET_INFORMATION = 0x0200
        BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_SET_INFORMATION, False, pid)
        if handle:
            ctypes.windll.kernel32.SetPriorityClass(handle, BELOW_NORMAL_PRIORITY_CLASS)
            ctypes.windll.kernel32.CloseHandle(handle)
    except Exception:
        pass


class WebRuntime:
    def __init__(self, window: Any) -> None:
        self.window = window
        self.mina = _module()
        self.games: list[dict[str, Any]] = []
        self.queue: list[dict[str, Any]] = []
        self.active: dict[str, dict[str, Any]] = {}
        self.lock = threading.RLock()
        self.closed = False
        self.health_state = {"status": "splash", "version": self.mina.VERSION}
        self.health_checked_at = 0.0
        self.health_busy = False
        self.startup_session_check_pending = True
        self.update_manifest_checked_at = 0.0
        self.auth_generation = 0
        self.login_busy = False
        self.user_count_busy = False
        self.update_cancel_event = threading.Event()
        self.update_busy = False
        self.window_maximized = False
        self.badge_stop_event = threading.Event()
        self.badge_thread: threading.Thread | None = None
        self._discord_web_session: dict[str, Any] | None = None
        self._badge_login_process = None
        self._badge_login_queue = None
        self._badge_login_session_file: Path | None = None
        self.tray_icon = None
        self._badge_session_file = self.mina.application_data_dir() / "badge_session.json"
        # Session is memory-only; remove any leftover file from previous versions.
        self._clear_badge_session()

    def _clear_badge_session(self) -> None:
        try:
            self._badge_session_file.unlink(missing_ok=True)
        except Exception:
            pass

    def start_tray(self) -> bool:
        if not pystray or not Image:
            return False
        try:
            icon_path = self.mina.resource_path("logo.ico")
            with Image.open(icon_path) as source:
                tray_image = source.convert("RGBA").resize((64, 64))
            labels = ("Log out", "Cleaning Casha", "End Task")
            menu = pystray.Menu(
                pystray.MenuItem(labels[0], self._tray_logout),
                pystray.MenuItem(labels[1], self._tray_clear_data),
                pystray.MenuItem(labels[2], self._tray_exit),
            )
            self.tray_icon = pystray.Icon("sb3_quest_completer", tray_image, self.mina.APP_NAME, menu)
            self.tray_icon.run_detached()
            return True
        except Exception as exc:
            print(f"[Tray] Could not start system tray icon: {exc}")
            self.tray_icon = None
            return False

    def _tray_logout(self, _icon=None, _item=None) -> None:
        self.logout()

    def _tray_exit(self, _icon=None, _item=None) -> None:
        self.close_window()

    def _tray_clear_data(self, _icon=None, _item=None) -> None:
        self._evaluate("window.sb3Web && window.sb3Web.clearAppDataAndRestart && window.sb3Web.clearAppDataAndRestart()")

    def load_language(self) -> str:
        try:
            path = self.mina.application_data_dir() / "settings.json"
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    lang = data.get("language", "en")
                    return lang if lang in ("en", "ar") else "en"
        except (OSError, ValueError, TypeError):
            pass
        return "en"

    def save_language(self, lang: str) -> None:
        if lang not in ("en", "ar"):
            return
        path = self.mina.application_data_dir() / "settings.json"
        try:
            data = {}
            if path.exists():
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data = loaded
            data["language"] = lang
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, ValueError, TypeError):
            pass

    def bootstrap(self) -> dict[str, Any]:
        session = self.mina.load_discord_session()
        theme = self._load_theme()
        user = session.get("user") or {}
        avatar = self._discord_avatar_url(user)
        user_count = self.mina._normalized_user_count(session.get("user_count"))
        return {
            "version": self.mina.VERSION,
            "authenticated": bool(session.get("refresh_token")),
            "has_saved_session": bool(session.get("refresh_token")),
            "theme": theme,
            "language": self.load_language(),
            "user": user,
            "avatar": avatar,
            "user_count": user_count,
            "games": self._public_games(),
            "queue": self._public_queue(),
        }

    @staticmethod
    def _discord_avatar_url(user: dict[str, Any]) -> str:
        user_id = str(user.get("id") or "")
        avatar_hash = str(user.get("avatar") or "")
        if user_id.isdigit() and avatar_hash and all(char.isalnum() or char == "_" for char in avatar_hash):
            extension = "gif" if avatar_hash.startswith("a_") else "png"
            return f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.{extension}?size=128"
        default_index = ((int(user_id) >> 22) % 6) if user_id.isdigit() else 0
        return f"https://cdn.discordapp.com/embed/avatars/{default_index}.png?size=128"

    @staticmethod
    def _preferences_file() -> Path:
        return _module().application_data_dir() / "settings.json"

    @classmethod
    def _load_theme(cls) -> str:
        try:
            data = json.loads(cls._preferences_file().read_text(encoding="utf-8"))
            v = data.get("theme") if isinstance(data, dict) else "red"
            return v if v in {"white","black","midnight","graphite","silver","red","purple","turquoise"} else "red"
        except (OSError, ValueError, TypeError):
            return "red"

    @classmethod
    def save_theme(cls, theme: str) -> None:
        if theme not in {"white","black","midnight","graphite","silver","red","purple","turquoise"}:
            return
        path = cls._preferences_file()
        try:
            data = {}
            if path.exists():
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data = loaded
            data["theme"] = theme
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, ValueError, TypeError):
            pass

    def refresh_library(self) -> None:
        if not requests:
            self._notify("Requests is not installed")
            return
        threading.Thread(target=self._load_library, daemon=True, name="sb3-web-library").start()

    def _load_library(self) -> None:
        try:
            r = requests.get(self.mina.DISCORD_DETECTABLE_URL, headers=self.mina.HEADERS, timeout=(5, 30))
            r.raise_for_status()
            data = r.json()
            if isinstance(data, dict):
                data = data.get("applications") or data.get("games") or data.get("data") or []
            games = []
            for raw in data if isinstance(data, list) else []:
                if not isinstance(raw, dict) or not raw.get("id") or not raw.get("name"):
                    continue
                item = dict(raw)
                item["_public_name"] = self.mina.display_name(item["name"])
                item["_exe"] = self.mina.win_executable(item)
                item["_platforms"] = self.mina.platforms_for_game(item)
                item["_featured_rank"] = self.mina.newest_game_rank(item["id"])
                games.append(item)
            games.sort(key=lambda i: (i["_featured_rank"], i["_public_name"].casefold()))
            with self.lock:
                self.games = games
            self._evaluate("window.sb3Web.setGames(%s)" % self._json(self._public_games()))
            self._notify("Discord library ready")
        except Exception as exc:
            self._notify(f"Library unavailable: {exc}")

    def check_updates(self) -> dict[str, Any]:
        if not requests or not self.mina.UPDATE_MANIFEST_URL:
            return {"status": "error", "reason": "updates_unavailable"}
        try:
            r = requests.get(self.mina.UPDATE_MANIFEST_URL, headers=self.mina.HEADERS, timeout=(5, 15))
            r.raise_for_status()
            m = r.json()
            latest = str(m.get("version") or "").strip()
            installer = str(m.get("installer_url") or "").strip()
            if latest and installer and _version_tuple(latest) > _version_tuple(self.mina.VERSION):
                state = {"status": "update", "version": self.mina.VERSION, "latest": latest, "manifest": m}
                with self.lock:
                    self.health_state = state
                return state
            return {"status": "up_to_date", "version": self.mina.VERSION}
        except Exception as exc:
            return {"status": "error", "reason": str(exc)}

    def _publish_health_state(self, state: dict[str, Any], auth_generation: int) -> dict[str, Any]:
        with self.lock:
            if auth_generation != self.auth_generation:
                return dict(self.health_state)
            self.health_state = state
            return dict(state)

    def health_check(self, full_check: bool = True) -> dict[str, Any]:
        if not full_check:
            return self._update_only_check()
        with self.lock:
            if self.login_busy:
                return {"status": "hold", "reason": "login_in_progress"}
            if self.queue or self.active:
                return {"status": "hold", "reason": "tasks_active"}
            now = time.monotonic()
            membership_gate_active = self.health_state.get("status") == "membership"
            cache_seconds = 0 if membership_gate_active else 15
            if self.health_busy:
                return {"status": "hold", "reason": "check_in_progress"}
            if now - self.health_checked_at < cache_seconds:
                return dict(self.health_state)
            self.health_busy = True
            self.health_checked_at = now
            startup_session_check = self.startup_session_check_pending
            auth_generation = self.auth_generation
            check_update_manifest = not membership_gate_active and now - self.update_manifest_checked_at >= 60
            if check_update_manifest:
                self.update_manifest_checked_at = now
            self.startup_session_check_pending = False
        try:
            if requests and check_update_manifest:
                try:
                    r = requests.get(self.mina.UPDATE_MANIFEST_URL, headers=self.mina.HEADERS, timeout=(2, 4))
                    r.raise_for_status()
                    m = r.json()
                    latest = str(m.get("version") or "").strip()
                    installer = str(m.get("installer_url") or "").strip()
                    if latest and installer and _version_tuple(latest) > _version_tuple(self.mina.VERSION):
                        state = {"status": "update", "version": self.mina.VERSION, "latest": latest, "manifest": m}
                        return self._publish_health_state(state, auth_generation)
                except Exception:
                    pass
            session = self.mina.load_discord_session()
            if not session.get("refresh_token"):
                state = {"status": "login", "reason": "missing_session", "version": self.mina.VERSION}
                return self._publish_health_state(state, auth_generation)
            valid, reason = self.mina.check_saved_discord_session(force_refresh=startup_session_check)
            if not valid:
                status = "membership" if reason == "not_in_guild" else "login"
                if reason == "network" and session.get("refresh_token"):
                    status = "membership" if startup_session_check or membership_gate_active else "main"
                state = {"status": status, "reason": reason, "version": self.mina.VERSION}
            else:
                state = {"status": "main", "reason": "ok", "version": self.mina.VERSION}
            return self._publish_health_state(state, auth_generation)
        finally:
            with self.lock:
                self.health_busy = False

    def _update_only_check(self) -> dict[str, Any]:
        with self.lock:
            now = time.monotonic()
            if self.health_busy or now - self.health_checked_at < 15:
                return dict(self.health_state)
            self.health_busy = True
            self.health_checked_at = now
            previous = dict(self.health_state)
        try:
            if requests:
                try:
                    r = requests.get(self.mina.UPDATE_MANIFEST_URL, headers=self.mina.HEADERS, timeout=(3, 8))
                    r.raise_for_status()
                    m = r.json()
                    latest = str(m.get("version") or "").strip()
                    installer = str(m.get("installer_url") or "").strip()
                    if latest and installer and _version_tuple(latest) > _version_tuple(self.mina.VERSION):
                        state = {"status": "update", "version": self.mina.VERSION, "latest": latest, "manifest": m}
                        with self.lock:
                            self.health_state = state
                        return dict(state)
                except Exception:
                    pass
            return previous
        finally:
            with self.lock:
                self.health_busy = False

    def open_login(self) -> None:
        with self.lock:
            if self.login_busy:
                return
            self.login_busy = True
            self.auth_generation += 1
            generation = self.auth_generation
            self.health_checked_at = 0.0
            self.health_state = {"status": "login", "reason": "login_in_progress", "version": self.mina.VERSION}
        try:
            threading.Thread(target=self._login_worker, args=(generation,), daemon=True, name="sb3-web-login").start()
        except Exception:
            with self.lock:
                if generation == self.auth_generation:
                    self.login_busy = False
            self._evaluate("window.sb3Web.setLoginBusy(false)")
            self._notify("Discord login could not be completed")

    def refresh_user_count(self) -> None:
        with self.lock:
            if self.user_count_busy:
                return
            self.user_count_busy = True

        def worker() -> None:
            try:
                count = self.mina.fetch_public_user_count()
                if count is None:
                    return
                self.mina.update_saved_discord_user_count(count)
                self._evaluate("window.sb3Web.setUserCount(%s)" % self._json(count))
            except Exception:
                pass
            finally:
                with self.lock:
                    self.user_count_busy = False

        threading.Thread(target=worker, daemon=True, name="sb3-user-count").start()

    def _login_worker(self, generation: int | None = None) -> None:
        if generation is None:
            with self.lock:
                self.auth_generation += 1
                generation = self.auth_generation
                self.login_busy = True
        try:
            old = self.mina.webview
            self.mina.webview = None
            try:
                valid, reason = self.mina.discord_login()
            finally:
                self.mina.webview = old
            if valid:
                with self.lock:
                    if generation != self.auth_generation:
                        return
                    self.health_state = {"status": "main", "reason": "ok", "version": self.mina.VERSION}
                    self.health_checked_at = 0.0
                self._evaluate("window.sb3Web.setLoginBusy(false); window.sb3Web.showScreen('main'); window.pywebview.api.bootstrap().then(window.sb3Web.bootstrap)")
                self.refresh_library()
                self.refresh_user_count()
            elif reason == "not_in_guild":
                with self.lock:
                    if generation != self.auth_generation:
                        return
                    self.health_state = {"status": "membership", "reason": "not_in_guild", "version": self.mina.VERSION}
                    self.health_checked_at = 0.0
                self._evaluate("window.sb3Web.setLoginBusy(false); window.sb3Web.setHasSavedSession(true); window.sb3Web.showScreen('membership')")
            else:
                with self.lock:
                    if generation != self.auth_generation:
                        return
                    self.health_state = {"status": "login", "reason": reason, "version": self.mina.VERSION}
                    self.health_checked_at = 0.0
                self._notify("Discord login could not be completed")
        except Exception as exc:
            with self.lock:
                if generation == self.auth_generation:
                    self.health_state = {"status": "login", "reason": "login_error", "version": self.mina.VERSION}
                    self.health_checked_at = 0.0
            self._notify(f"Login failed: {exc}")
        finally:
            with self.lock:
                if generation == self.auth_generation:
                    self.login_busy = False
                    reset_login_button = True
                else:
                    reset_login_button = False
            if reset_login_button:
                self._evaluate("window.sb3Web.setLoginBusy(false)")

    def open_support(self) -> None:
        with self.lock:
            if self.health_state.get("status") == "membership" and not self.login_busy:
                self.auth_generation += 1
                self.health_checked_at = 0.0
        webbrowser.open_new_tab(self.mina.SUPPORT_DISCORD_URL)

    def refresh_membership(self) -> None:
        def w():
            try:
                valid, reason = self.mina.check_saved_discord_session(force_refresh=False)
                if valid:
                    with self.lock:
                        self.health_state = {"status": "main", "reason": "ok", "version": self.mina.VERSION}
                    self._evaluate("window.sb3Web.setMembershipBusy(false, 'Membership confirmed.'); window.sb3Web.showScreen('main'); window.pywebview.api.bootstrap().then(window.sb3Web.bootstrap)")
                    self.refresh_library()
                    self.refresh_user_count()
                elif reason == "not_in_guild":
                    self._evaluate("window.sb3Web.setMembershipBusy(false, 'Join the server first, then try again.')")
                    self._notify("You are not a member of the required server yet")
                else:
                    self._evaluate("window.sb3Web.setMembershipBusy(false, 'Could not check membership. Please try again.')")
            except Exception as exc:
                self._evaluate("window.sb3Web.setMembershipBusy(false, 'Could not check membership. Please try again.')")
                self._notify(f"Membership check failed: {exc}")
        threading.Thread(target=w, daemon=True, name="sb3-web-membership").start()

    def logout(self) -> None:
        self.stop_all()
        self.stop_badge_completion()
        self._discord_web_session = None
        self._clear_badge_session()
        self.mina.clear_discord_session()
        with self.lock:
            self.auth_generation += 1
            self.login_busy = False
            self.health_state = {"status": "login", "reason": "missing_session", "version": self.mina.VERSION}
            self.health_checked_at = 0.0
        self._evaluate("window.sb3Web.showScreen('login')")

    def install_update(self) -> None:
        with self.lock:
            if self.update_busy:
                return
            self.update_busy = True
        self.update_cancel_event.clear()
        with self.lock:
            manifest = dict(self.health_state.get("manifest") or {})
        if not manifest:
            with self.lock:
                self.update_busy = False
            self._notify("Update information is not ready yet")
            return
        self._evaluate("document.getElementById('update-button').hidden=true;document.getElementById('cancel-update').hidden=false")
        threading.Thread(target=self._download_update_worker, args=(manifest,), daemon=True, name="sb3-web-update-download").start()

    def cancel_update(self) -> None:
        with self.lock:
            if self.update_busy:
                self.update_cancel_event.set()
        self._update_ui("Cancelling update…")

    def _update_ui(self, message: str, ratio: float | None = None) -> None:
        payload = self._json(str(message))
        progress = ""
        if ratio is not None:
            progress = f";document.getElementById('update-progress-fill').style.width='{max(0,min(100,ratio*100)):.1f}%'"
        self._evaluate(f"document.getElementById('update-status').textContent={payload}{progress}")

    def _update_meta(self, received: int, total: int, started_at: float) -> None:
        size = self._format_bytes(total) if total else "Unknown size"
        elapsed = max(0.01, time.monotonic() - started_at)
        speed = received / elapsed
        remaining = "Calculating…" if not speed or not total else self._format_duration((total - received) / speed)
        self._evaluate("document.getElementById('update-remaining').textContent=%s;document.getElementById('update-size').textContent=%s" %
                        (self._json(f"Time remaining: {remaining}"), self._json(f"Update size: {size}")))

    @staticmethod
    def _format_bytes(v: int) -> str:
        a = float(max(0, v))
        for u in ("B", "KB", "MB", "GB"):
            if a < 1024 or u == "GB":
                return f"{a:.1f} {u}" if u != "B" else f"{int(a)} B"
            a /= 1024
        return "Unknown size"

    @staticmethod
    def _format_duration(s: float) -> str:
        t = max(0, int(s))
        mn, sc = divmod(t, 60)
        h, mn = divmod(mn, 60)
        return f"{h}h {mn:02d}m {sc:02d}s" if h else f"{mn}m {sc:02d}s"

    def _download_update_worker(self, manifest: dict[str, Any]) -> None:
        temp_path: Path | None = None
        try:
            if os.name != "nt":
                raise RuntimeError("Windows installer can only run on Windows")
            package_url = str(manifest.get("package_url") or "").strip()
            latest = str(manifest.get("version") or "latest").strip()
            if not package_url:
                raise ValueError("update package URL is missing")
            self._evaluate("document.getElementById('update-button').disabled=true")
            self._update_ui("Downloading update…", 0.0)
            download = requests.get(package_url, timeout=(10, 120), stream=True)
            download.raise_for_status()
            total = int(download.headers.get("content-length") or manifest.get("package_size") or 0)
            received = 0
            started_at = time.monotonic()
            last_meta = 0.0
            self._update_meta(0, total, started_at)
            temp_path = Path(tempfile.gettempdir()) / f"SB3QuestCompleter-update-{latest}.zip"
            with temp_path.open("wb") as target:
                for chunk in download.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    if self.update_cancel_event.is_set():
                        temp_path.unlink(missing_ok=True)
                        self._evaluate("document.getElementById('update-button').hidden=false;document.getElementById('cancel-update').hidden=true;document.getElementById('update-progress-fill').style.width='0%'")
                        self._update_ui("Update cancelled")
                        return
                    target.write(chunk)
                    received += len(chunk)
                    self._update_ui(f"Downloading update… {int(received / total * 100) if total else 0}%",
                                    received / total if total else None)
                    if time.monotonic() - last_meta >= 0.25 or (total and received >= total):
                        self._update_meta(received, total, started_at)
                        last_meta = time.monotonic()
            expected_hash = str(manifest.get("package_sha256") or manifest.get("sha256") or "").strip().casefold()
            if expected_hash:
                digest = hashlib.sha256(temp_path.read_bytes()).hexdigest().casefold()
                if digest != expected_hash:
                    raise ValueError("update checksum mismatch")
            install_dir = Path(sys.executable).resolve().parent
            app_path = Path(sys.executable).resolve()
            updater_path = install_dir / "SB3Updater.exe"
            if not updater_path.exists():
                updater_path = self.mina.resource_path("SB3Updater.exe")
            if not updater_path.exists():
                raise FileNotFoundError("SB3Updater.exe is missing")
            self._update_ui("Installing update…", 1.0)
            subprocess.Popen([str(updater_path), str(temp_path), str(install_dir), str(os.getpid()), str(app_path)], close_fds=True)
            threading.Timer(0.2, lambda: os._exit(0)).start()
        except Exception as exc:
            if temp_path:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            self._evaluate("document.getElementById('update-button').hidden=false;document.getElementById('cancel-update').hidden=true")
            self._update_ui(f"Update failed: {exc}")
        finally:
            with self.lock:
                self.update_busy = False

    def add_to_queue(self, game_id: str) -> None:
        with self.lock:
            game = next((g for g in self.games if str(g.get("id")) == game_id), None)
            if not game or any(str(g.get("id")) == game_id for g in self.queue):
                return
            item = dict(game)
            item["exe"] = {"name": item.get("_exe") or ""}
            self.queue.append(item)
        self._sync_queue()

    def remove_from_queue(self, game_id: str) -> None:
        self.stop_quest(game_id)
        with self.lock:
            self.queue = [g for g in self.queue if str(g.get("id")) != game_id]
        self._sync_queue()

    def run_quest(self, game_id: str) -> bool:
        with self.lock:
            quest = next((g for g in self.queue if str(g.get("id")) == game_id), None)
        if not quest or game_id in self.active:
            return False
        platforms = self.mina.platforms_for_game(quest) or tuple(quest.get("_platforms") or ())
        if not platforms:
            self._notify("No verified PC launcher found")
            return False
        try:
            self._start_process(quest, platforms[0])
        except Exception as exc:
            self._notify(f"Launch failed: {exc}")
            return False
        return True

    def _start_process(self, quest: dict[str, Any], platform: str) -> None:
        qid = str(quest["id"])
        session_id = str(int(time.time()))
        full_path = str((quest.get("exe") or {}).get("name") or "game.exe").replace("\\", "/").lstrip("/")
        exe_dir, exe_file = os.path.split(full_path) if "/" in full_path else ("", full_path)
        base = Path.cwd() / "games" / qid / session_id / exe_dir
        base.mkdir(parents=True, exist_ok=True)
        temp_exe = base / (exe_file or "game.exe")
        source = Path(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]).resolve()
        shutil.copy2(source, temp_exe)
        icon = self.mina.resource_path("logo.ico")
        if icon.exists():
            shutil.copy2(icon, base / "logo.ico")
        stop_signal = base / "stop.signal"
        command = ([str(temp_exe), "--run-game", quest["name"], platform, str(stop_signal)]
                   if getattr(sys, "frozen", False) else
                   [sys.executable, str(temp_exe), "--run-game", quest["name"], platform, str(stop_signal)])
        proc = subprocess.Popen(command, cwd=str(base))
        rpc = None
        presence = getattr(self.mina, "Presence", None)
        if presence:
            for _ in range(3):
                try:
                    rpc = presence(str(quest["id"]))
                    rpc.connect()
                    rpc.update(state=f"Quest Active ({platform})", details=f"Playing {quest['name']}",
                               start=int(time.time()), instance=False)
                    break
                except Exception:
                    rpc = None
                    time.sleep(1)
        with self.lock:
            self.active[qid] = {
                "proc": proc, "stop_signal": stop_signal,
                "session_path": Path.cwd() / "games" / qid,
                "started_at": time.monotonic(), "rpc": rpc,
                "started_epoch": int(time.time()), "platform": platform,
                "display_name": quest.get("_public_name") or quest.get("name"),
            }
        self._sync_queue()
        threading.Thread(target=self._watch_process, args=(qid, proc), daemon=True, name=f"sb3-web-watch-{qid}").start()
        if rpc:
            threading.Thread(target=self._rpc_loop, args=(qid, rpc, proc, quest, platform), daemon=True, name=f"sb3-web-rpc-{qid}").start()

    def _rpc_loop(self, qid, rpc, proc, quest, platform) -> None:
        while True:
            with self.lock:
                if qid not in self.active:
                    return
                started_epoch = int(self.active[qid].get("started_epoch") or time.time())
            if proc.poll() is not None:
                return
            try:
                rpc.update(state=f"Quest Active ({platform})", details=f"Playing {quest['name']}",
                           start=started_epoch, instance=False)
            except Exception:
                return
            time.sleep(15)

    def _watch_process(self, qid: str, proc) -> None:
        proc.wait()
        with self.lock:
            data = self.active.pop(qid, None)
        if data:
            rpc = data.get("rpc")
            if rpc:
                try:
                    rpc.close()
                except Exception:
                    pass
            shutil.rmtree(data["session_path"], ignore_errors=True)
        self._sync_queue()

    def stop_quest(self, game_id: str) -> None:
        with self.lock:
            data = self.active.pop(game_id, None)
        if not data:
            return
        try:
            Path(data["stop_signal"]).touch(exist_ok=True)
            proc = data.get("proc")
            if proc and proc.poll() is None:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=5)
                else:
                    proc.kill()
        except (OSError, subprocess.TimeoutExpired):
            pass
        rpc = data.get("rpc")
        if rpc:
            try:
                rpc.close()
            except Exception:
                pass
        shutil.rmtree(data["session_path"], ignore_errors=True)
        self._sync_queue()

    def stop_all(self) -> None:
        for gid in list(self.active):
            self.stop_quest(str(gid))

    def run_badge_spoof(self) -> dict:
        try:
            from science_client import ScienceClient
            from session_extract import open_discord_web_for_token
        except ImportError as e:
            return {"ok": False, "error": f"missing_module: {e}"}
        session = open_discord_web_for_token(timeout_seconds=150)
        auth = (session.get("authorization") or "").strip()
        cookie = (session.get("cookie") or "").strip()
        sp = (session.get("super_properties") or "").strip()
        fp = (session.get("fingerprint") or "").strip()
        if not auth:
            return {"ok": False, "error": "failed_to_extract_token"}
        games = list(self.games or [])[:150]
        if not games:
            return {"ok": False, "error": "no_games_loaded"}
        try:
            client = ScienceClient(auth, cookie=cookie, super_properties=sp, fingerprint=fp)
            client.fetch_analytics_token()
            if hasattr(client, "claim_playtime"):
                batches = client.claim_playtime(games, hours_per_game=50.0)
            else:
                batches = client.claim_playtime_batched(
                    games,
                    total_hours=50.0 * len(games),
                    target_duration_seconds=60.0,
                )
            return {"ok": True, "batches": batches, "games": len(games)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    @staticmethod
    def _history_file() -> Path:
        return _module().application_data_dir() / "badge_history.json"

    def _load_history(self) -> dict[str, Any]:
        path = self._history_file()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def _save_history(self, data: dict[str, Any]) -> None:
        path = self._history_file()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, ValueError, TypeError):
            pass

    def _bump_history(self, variety: int = 0, hours: int = 0, game_id: str | None = None) -> None:
        hist = self._load_history()
        hist["sent_variety_max"] = max(int(hist.get("sent_variety_max", 0)), int(variety or 0))
        hist["sent_time_total"] = int(hist.get("sent_time_total", 0)) + int(hours or 0)
        if game_id:
            ids = list(dict.fromkeys(str(item) for item in hist.get("time_game_ids", []) if item))
            if str(game_id) not in ids:
                ids.append(str(game_id))
            hist["time_game_ids"] = ids
        hist["last_sent_at"] = int(time.time())
        self._save_history(hist)

    def clear_badge_history(self) -> dict[str, Any]:
        try:
            self._history_file().unlink(missing_ok=True)
        except OSError:
            pass
        return {"ok": True}

    def clear_app_data_and_restart(self) -> dict[str, Any]:
        badge_thread = self.badge_thread
        if badge_thread and badge_thread.is_alive():
            self.stop_badge_completion()
            badge_thread.join(timeout=5)
            if badge_thread.is_alive():
                return {"ok": False, "error": "badge_task_stopping"}
        try:
            root = self.mina.application_data_dir().parent
            for folder_name in (self.mina.APP_DATA_DIR_NAME, self.mina.LEGACY_APP_DATA_DIR_NAME):
                path = root / folder_name
                if path.exists():
                    shutil.rmtree(path)
            if getattr(sys, "frozen", False):
                command = [sys.executable, "--restart-app", str(os.getpid())]
            else:
                command = [sys.executable, str(Path(self.mina.__file__).resolve()), "--restart-app", str(os.getpid())]
            env = os.environ.copy()
            env.pop("_MEIPASS2", None)
            env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
            kwargs: dict[str, Any] = {"cwd": str(Path(sys.executable).resolve().parent), "env": env, "close_fds": True}
            if os.name == "nt":
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.Popen(command, **kwargs)
        except OSError as exc:
            return {"ok": False, "error": f"clear_or_restart_failed: {exc}"}
        threading.Timer(0.25, self.close_window).start()
        return {"ok": True}

    def badge_login_state(self) -> dict[str, Any]:
        return {"authenticated": bool(self._discord_web_session and self._discord_web_session.get("authorization"))}

    def login_discord_web(self) -> dict[str, Any]:
        if self._badge_login_process is not None and self._badge_login_process.is_alive():
            return {"ok": False, "error": "already_running"}
        try:
            ctx = mp.get_context("spawn")
        except Exception:
            ctx = mp.get_context()
        try:
            session_file = Path(tempfile.gettempdir()) / f"sb3_badge_session_{os.getpid()}_{int(time.time())}.json"
            try:
                session_file.unlink(missing_ok=True)
            except OSError:
                pass
            process = ctx.Process(target=_discord_web_login_worker, args=(str(session_file),), daemon=True)
            process.start()
            _lower_subprocess_priority(process.pid)
        except Exception as e:
            return {"ok": False, "error": f"spawn_failed: {e}"}
        self._badge_login_process = process
        self._badge_login_session_file = session_file
        threading.Thread(target=self._watch_badge_login, daemon=True, name="sb3-badge-login-watcher").start()
        return {"ok": True}

    def _watch_badge_login(self) -> None:
        process = self._badge_login_process
        session_file = self._badge_login_session_file
        try:
            process.join(timeout=200)
            if process.is_alive():
                process.terminate()
                process.join(timeout=5)
                self._evaluate(f"window.sb3Web.onBadgeLoginResult({self._json({'ok': False, 'error': 'timeout'})})")
                return
            if not session_file or not session_file.exists():
                exit_code = getattr(process, "exitcode", None) if process else None
                error = f"worker_exit_{exit_code}" if exit_code not in (None, 0) else "no_result_file"
                print(f"[Badge login] Result file missing; {error}")
                self._evaluate(f"window.sb3Web.onBadgeLoginResult({self._json({'ok': False, 'error': error})})")
                return
            try:
                result = json.loads(session_file.read_text(encoding="utf-8"))
            except Exception as e:
                self._evaluate(f"window.sb3Web.onBadgeLoginResult({self._json({'ok': False, 'error': f'parse_error: {e}'})})")
                return
status_summary = {
                        "token": bool((session.get("authorization") or "").strip()),
                        "sp": bool((session.get("super_properties") or "").strip()),
                        "fp": bool((session.get("fingerprint") or "").strip()),
                        "user": bool(isinstance(user_info, dict) and user_info.get("id")),
                    }
                    print("[Badge login] Extraction status:", status_summary)
                    self._evaluate(
                        f"window.sb3Web.onBadgeLoginResult({self._json({'ok': True, 'user': user_info, 'avatar_url': avatar_url, 'status': status_summary})})"
                    )

                    # Fetch web user info for badges header
                    user_info = session.get("user") if isinstance(session.get("user"), dict) else None
                    avatar_url = ""
                    try:
                        if requests:
                            headers = {
                                "Authorization": session.get("authorization", "").strip(),
                                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                                "Accept": "*/*",
                                "Origin": "https://discord.com",
                                "Referer": "https://discord.com/channels/@me",
                            }
                            if session.get("super_properties"):
                                headers["X-Super-Properties"] = session["super_properties"]
                            if session.get("fingerprint"):
                                headers["X-Fingerprint"] = session["fingerprint"]
                            if session.get("cookie"):
                                headers["Cookie"] = session["cookie"]
                            r = requests.get("https://discord.com/api/v9/users/@me", headers=headers, timeout=15)
                            if r.status_code == 200:
                                me = r.json()
                                user_info = {
                                    "id": str(me.get("id") or ""),
                                    "username": me.get("username") or "",
                                    "global_name": me.get("global_name") or "",
                                    "avatar": me.get("avatar") or "",
                                }
                    except Exception as exc:
                        print(f"[Badge login] user fetch failed: {exc}")

                    if isinstance(user_info, dict) and user_info.get("id"):
                        uid = str(user_info.get("id"))
                        ahash = str(user_info.get("avatar") or "")
                        if ahash:
                            ext = "gif" if ahash.startswith("a_") else "png"
                            avatar_url = f"https://cdn.discordapp.com/avatars/{uid}/{ahash}.{ext}?size=128"
                        else:
                            idx = ((int(uid) >> 22) % 6) if uid.isdigit() else 0
                            avatar_url = f"https://cdn.discordapp.com/embed/avatars/{idx}.png?size=128"

                    self._evaluate(
                        f"window.sb3Web.onBadgeLoginResult({self._json({'ok': True, 'user': user_info, 'avatar_url': avatar_url})})"
                    )
                else:
                    self._evaluate(f"window.sb3Web.onBadgeLoginResult({self._json({'ok': False, 'error': 'empty_token'})})")
            else:
                err = result.get("error", "unknown")
                trace = result.get("trace", "")
                print(f"[Badge login] Error: {err}")
                if trace:
                    print(trace)
                self._evaluate(f"window.sb3Web.onBadgeLoginResult({self._json({'ok': False, 'error': err})})")
        except Exception as e:
            self._evaluate(f"window.sb3Web.onBadgeLoginResult({self._json({'ok': False, 'error': str(e)})})")
        finally:
            try:
                if session_file:
                    session_file.unlink(missing_ok=True)
            except OSError:
                pass
            self._badge_login_session_file = None

    def check_account_badges(self) -> dict[str, Any]:
        session = self._discord_web_session or {}
        auth = (session.get("authorization") or "").strip()
        cookie = (session.get("cookie") or "").strip()
        sp = (session.get("super_properties") or "").strip()
        fp = (session.get("fingerprint") or "").strip()
        if not auth:
            return {"ok": False, "error": "not_authenticated"}
        if not requests:
            return {"ok": False, "error": "requests_missing"}

        headers = {
            "Authorization": auth,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "*/*",
            "Origin": "https://discord.com",
            "Referer": "https://discord.com/channels/@me",
        }
        if cookie:
            headers["Cookie"] = cookie
        if sp:
            headers["X-Super-Properties"] = sp
        if fp:
            headers["X-Fingerprint"] = fp

        try:
            r = requests.get("https://discord.com/api/v9/users/@me", headers=headers, timeout=15)
            r.raise_for_status()
            me = r.json()
            user_id = me.get("id")
            flags = int(me.get("flags") or 0)

            hypesquad = None
            if flags & (1 << 6):
                hypesquad = "Bravery"
            elif flags & (1 << 7):
                hypesquad = "Brilliance"
            elif flags & (1 << 8):
                hypesquad = "Balance"

            badges_data: list[dict[str, Any]] = []
            catalog_error = None
            try:
                rb = requests.get("https://discord.com/api/v9/users/@me/badges", headers=headers, timeout=15)
                if rb.status_code == 404:
                    catalog_error = "catalog_404_need_newer_build"
                elif rb.status_code in (200, 204):
                    raw = rb.json() if rb.text else {}
                    if isinstance(raw, list):
                        badges_data = raw
                    elif isinstance(raw, dict):
                        badges_data = raw.get("badges") or raw.get("items") or []
                else:
                    catalog_error = f"http_{rb.status_code}"
            except Exception as e:
                catalog_error = str(e)

            variety_earned_val = 0
            variety_next_threshold = 0
            variety_total_tiers = 0
            variety_earned_tiers = 0
            time_earned_val = 0
            time_next_threshold = 0
            time_total_tiers = 0
            time_earned_tiers = 0

            for b in badges_data:
                name = (b.get("name") or "").lower()
                desc = (b.get("description") or "").lower()
                key = name + " " + desc
                is_variety = ("variety" in key) or ("unique games" in key) or ("games played" in key)
                is_time = ("time" in key) or ("playtime" in key) or ("hours played" in key) or ("hours" in key)
                if not (is_variety or is_time):
                    continue

                owned = bool(b.get("owned"))
                tiers = b.get("tiers") or []
                total_tiers = len(tiers)
                current_tier = b.get("current_tier") if isinstance(b.get("current_tier"), dict) else None
                next_tier = b.get("next_tier") if isinstance(b.get("next_tier"), dict) else None
                progress = b.get("progress") or []

                cur_val = 0
                thr_val = 0
                if isinstance(progress, list) and progress:
                    p = progress[0]
                    try:
                        cur_val = int(p.get("current") or 0)
                        thr_val = int(p.get("threshold") or 0)
                    except (TypeError, ValueError):
                        pass

                earned_tiers = 0
                if owned:
                    earned_tiers = total_tiers if total_tiers else 1
                elif current_tier:
                    try:
                        earned_tiers = int(current_tier.get("tier") or 0)
                    except (TypeError, ValueError):
                        earned_tiers = 0

                if is_variety:
                    variety_earned_val = max(variety_earned_val, cur_val)
                    variety_total_tiers = max(variety_total_tiers, total_tiers)
                    variety_earned_tiers = max(variety_earned_tiers, earned_tiers)
                    if next_tier:
                        try:
                            nt = int(next_tier.get("requirements", {}).get("threshold") or 0) or thr_val
                        except Exception:
                            nt = thr_val
                        variety_next_threshold = max(variety_next_threshold, nt)
                    elif thr_val:
                        variety_next_threshold = max(variety_next_threshold, thr_val)

                if is_time:
                    time_earned_val = max(time_earned_val, cur_val)
                    time_total_tiers = max(time_total_tiers, total_tiers)
                    time_earned_tiers = max(time_earned_tiers, earned_tiers)
                    if next_tier:
                        try:
                            nt = int(next_tier.get("requirements", {}).get("threshold") or 0) or thr_val
                        except Exception:
                            nt = thr_val
                        time_next_threshold = max(time_next_threshold, nt)
                    elif thr_val:
                        time_next_threshold = max(time_next_threshold, thr_val)

            hist = self._load_history()
            sent_variety_max = int(hist.get("sent_variety_max", 0))
            sent_time_total = int(hist.get("sent_time_total", 0))
            variety_pending = max(0, sent_variety_max - variety_earned_val)
            time_pending = max(0, sent_time_total - time_earned_val)
            variety_remaining = max(0, variety_next_threshold - variety_earned_val) if variety_next_threshold else 0
            time_remaining = max(0, time_next_threshold - time_earned_val) if time_next_threshold else 0

            return {
                "ok": True,
                "user_id": user_id,
                "username": me.get("username"),
                "global_name": me.get("global_name"),
                "hypesquad": hypesquad,
                "catalog_error": catalog_error,
                "variety": {
                    "earned": variety_earned_val,
                    "pending": variety_pending,
                    "remaining": variety_remaining,
                    "next_threshold": variety_next_threshold,
                    "sent_max": sent_variety_max,
                    "tiers_earned": variety_earned_tiers,
                    "tiers_total": variety_total_tiers,
                },
                "time": {
                    "earned": time_earned_val,
                    "pending": time_pending,
                    "remaining": time_remaining,
                    "next_threshold": time_next_threshold,
                    "sent_total": sent_time_total,
                    "tiers_earned": time_earned_tiers,
                    "tiers_total": time_total_tiers,
                },
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _build_badge_plan(self, options: dict[str, Any]) -> list[dict[str, Any]]:
        valid_sections = _normalize_badge_sections(options.get("sections") or [])
        if not valid_sections:
            return []
        with self.lock:
            games = list(self.games)
        used_game_ids = {str(item) for item in self._load_history().get("time_game_ids", [])}
        eligible_game_ids = {
            app_id for game in games
            if (app_id := str(game.get("id") or game.get("application_id") or ""))
            and app_id not in used_game_ids
        }
        return _badge_workload_plan(valid_sections, len(games), len(eligible_game_ids))

    def estimate_badge_completion(self, options: dict[str, Any]) -> dict[str, Any]:
        plan = self._build_badge_plan(options)
        if not plan:
            return {"ok": False, "error": "no_valid_sections"}
        return {
            "ok": True,
            "sections": len(plan),
            "estimated_seconds": round(sum(item["estimated_seconds"] for item in plan), 1),
            "plan": plan,
        }

    def start_badge_completion(self, options: dict[str, Any]) -> dict[str, Any]:
        if self.badge_thread and self.badge_thread.is_alive():
            return {"ok": False, "error": "already_running"}
        if not (self._discord_web_session and self._discord_web_session.get("authorization")):
            return {"ok": False, "error": "not_authenticated"}
        estimate = self.estimate_badge_completion(options)
        if not estimate.get("ok"):
            return estimate
        plan = estimate["plan"]
        self._evaluate("window.updateBadgePlan(%s)" % self._json(plan))
        self.badge_stop_event.clear()
        self.badge_thread = threading.Thread(target=self._run_badge_worker, args=(plan,), daemon=True, name="sb3-badge-worker")
        self.badge_thread.start()
        return {"ok": True, "sections": len(plan), "plan": plan}

    def _run_badge_worker(self, sections: list[dict[str, Any]]) -> None:
        results = {}
        for section in sections:
            requested = 1.0 if section["type"] == "hypesquad" else max(
                0.0, float(section.get("requested", section.get("value", 0)) or 0)
            )
            results[section["type"]] = {
                "type": section["type"],
                "requested": int(requested) if requested.is_integer() else requested,
                "completed": 0,
                "remaining": int(requested) if requested.is_integer() else requested,
                "executable": int(section.get("executable", section.get("target", requested)) or 0),
                "unit": section.get("unit") or ("games" if section["type"] == "variety" else "hrs" if section["type"] == "time" else "badge"),
                "state": "pending",
            }

        current_section = None
        error = None
        error_stage = None
        diagnostics = {
            "auth_present": False,
            "cookie_len": 0,
            "sp_len": 0,
            "fp_len": 0,
            "games_loaded": 0,
            "analytics_token_fetched": False,
        }

        def report(stype: str, completed: float, eta_seconds: float, state: str = "running") -> None:
            result = results[stype]
            requested = float(result["requested"])
            value = max(0.0, min(requested, float(completed)))
            result["completed"] = int(value) if value.is_integer() else round(value, 1)
            result["remaining"] = int(requested - value) if (requested - value).is_integer() else round(requested - value, 1)
            result["state"] = state
            self._send_badge_progress(
                stype,
                result["completed"],
                result["requested"],
                max(0.0, float(eta_seconds)),
                result["unit"],
                result["executable"],
                state,
            )

        def finish() -> None:
            # Treat "unavailable" sections (like HypeSquad) as non-failures
            relevant = [item for item in results.values() if item["state"] not in ("unavailable", "skipped")]
            if not relevant:
                status = "success"  # nothing actionable failed
            else:
                all_complete = all(float(item["completed"]) >= float(item["requested"]) for item in relevant)
                any_complete = any(float(item["completed"]) > 0 for item in relevant)
                if all_complete:
                    status = "success"
                elif self.badge_stop_event.is_set():
                    status = "cancelled"
                elif error:
                    status = "partial" if any_complete else "failed"
                else:
                    status = "partial"
            for item in results.values():
                if item["state"] in ("unavailable", "skipped"):
                    continue
                if float(item["completed"]) >= float(item["requested"]):
                    item["state"] = "complete"
                elif status == "cancelled":
                    item["state"] = "cancelled"
                elif error and item["type"] == current_section:
                    item["state"] = "failed"
                elif item["state"] == "running":
                    item["state"] = "partial"
            self._send_badge_complete({
                "status": status,
                "sections": list(results.values()),
                "error": error,
                "error_stage": error_stage,
                "diagnostics": diagnostics,
            })

        stage = "prepare"
        try:
            stage = "import_science_client"
            from science_client import ScienceClient

            stage = "read_session"
            session = self._discord_web_session or {}
            auth = (session.get("authorization") or "").strip()
            cookie = (session.get("cookie") or "").strip()
            sp = (session.get("super_properties") or "").strip()
            fp = (session.get("fingerprint") or "").strip()
            diagnostics["auth_present"] = bool(auth)
            diagnostics["cookie_len"] = len(cookie)
            diagnostics["sp_len"] = len(sp)
            diagnostics["fp_len"] = len(fp)
            if not auth:
                error_stage = "auth"
                error = "missing_auth_token: no Discord session found. Please login to Discord Web again."
                return

            stage = "load_games"
            with self.lock:
                games = list(self.games or [])
            diagnostics["games_loaded"] = len(games)

            stage = "create_client"
            client = ScienceClient(auth, cookie=cookie, super_properties=sp, fingerprint=fp)

            stage = "fetch_analytics_token"
            client.fetch_analytics_token()
            diagnostics["analytics_token_fetched"] = True

            for section in sections:
                if self.badge_stop_event.is_set():
                    break
                stype = section["type"]
                current_section = stype
                result = results[stype]
                requested = float(result["requested"])
                executable = max(0, int(section.get("executable", section.get("target", requested)) or 0))
                stage = f"section:{stype}"
                print(f"[Badge] section={stype} requested={requested} executable={executable} games={len(games)}")

                if stype == "hypesquad":
                    if not (sp and fp):
                        print("[Badge] Skipping HypeSquad: SP or FP missing.")
                        results[stype]["state"] = "unavailable"
                        report(stype, 0, 0, "unavailable")
                        continue
                    report(stype, 0, 2.0)
                    try:
                        ok = client.set_hypesquad(section["value"])
                        if ok:
                            report(stype, 1, 0, "complete")
                        else:
                            results[stype]["state"] = "unavailable"
                            report(stype, 0, 0, "unavailable")
                            print("[Badge] HypeSquad unavailable (likely deprecated endpoint), continuing...")
                    except Exception as hsq_exc:
                        print(f"[Badge] HypeSquad exception: {hsq_exc}")
                        results[stype]["state"] = "unavailable"
                        report(stype, 0, 0, "unavailable")
                    continue

                elif stype == "variety":
                    variety_games = games[:executable]
                    section_started = time.monotonic()

                    def report_variety_progress(sent: int) -> None:
                        elapsed = max(0.0, time.monotonic() - section_started)
                        effective_elapsed = max(elapsed, sent / BADGE_VARIETY_GAMES_PER_SECOND)
                        rate = sent / effective_elapsed if effective_elapsed > 0 else BADGE_VARIETY_GAMES_PER_SECOND
                        eta = (max(0, executable - sent) / max(rate, 0.001))
                        state = "complete" if sent >= requested else "partial" if sent >= executable else "running"
                        report(stype, sent, eta, state)

                    report_variety_progress(0)
                    if executable and not self.badge_stop_event.is_set():
                        sent = client.claim_variety_batched(
                            variety_games,
                            max_games=BADGE_VARIETY_MAX_GAMES,
                            target_duration_seconds=executable / BADGE_VARIETY_GAMES_PER_SECOND,
                            progress_callback=lambda current, _total: report_variety_progress(current),
                            stop_check=self.badge_stop_event.is_set,
                        )
                        report_variety_progress(sent)
                        if sent:
                            self._bump_history(variety=sent)
                    if not executable:
                        result["state"] = "unavailable"

                elif stype == "time":
                    total_hours = float(result["executable"])
                    available_games = []
                    unique_ids = set()
                    for game in games:
                        app_id = str(game.get("id") or game.get("application_id") or "")
                        if app_id and app_id not in unique_ids:
                            available_games.append(game)
                            unique_ids.add(app_id)
                    section_started = time.monotonic()

                    def report_time_progress(sent: float) -> None:
                        elapsed = max(0.0, time.monotonic() - section_started)
                        effective_elapsed = max(elapsed, sent / BADGE_TIME_HOURS_PER_SECOND)
                        rate = sent / effective_elapsed if effective_elapsed > 0 else BADGE_TIME_HOURS_PER_SECOND
                        eta = max(0.0, total_hours - sent) / max(rate, 0.001)
                        state = "complete" if sent >= requested else "partial" if sent >= total_hours else "running"
                        report(stype, sent, eta, state)

                    report_time_progress(0.0)
                    if total_hours > 0 and not self.badge_stop_event.is_set():
                        client.claim_playtime_batched(
                            available_games,
                            total_hours=total_hours,
                            target_duration_seconds=total_hours / BADGE_TIME_HOURS_PER_SECOND,
                            progress_callback=lambda current, _total: report_time_progress(
                                min(total_hours, current)
                            ),
                            game_callback=lambda game_id, hours: self._bump_history(hours=int(hours), game_id=game_id),
                            stop_check=self.badge_stop_event.is_set,
                        )
                    elif total_hours <= 0:
                        result["state"] = "unavailable"

        except Exception as exc:
            error_stage = stage
            error = f"{type(exc).__name__}: {exc}"
            if current_section and results[current_section]["state"] != "complete":
                results[current_section]["state"] = "failed"
            print(f"[Badge] worker failed at {error_stage}: {error}")
        finally:
            finish()

    def _send_badge_progress(self, section, completed, requested, eta_seconds, unit="", executable=None, state="running") -> None:
        payload = self._json({
            "section": section,
            "completed": completed,
            "requested": requested,
            "executable": requested if executable is None else executable,
            "remaining": max(0, requested - completed),
            "eta_seconds": eta_seconds,
            "unit": unit,
            "state": state,
        })
        self._evaluate(f"window.updateBadgeProgress({payload})")

    def _send_badge_error(self, message: str) -> None:
        self._evaluate("window.showBadgeError(%s)" % self._json(str(message)))

    def _send_badge_complete(self, summary: dict[str, Any] | None = None) -> None:
        self._evaluate("window.badgeCompletionDone(%s)" % self._json(summary or {"status": "success", "sections": []}))

    def stop_badge_completion(self) -> None:
        self.badge_stop_event.set()

    def close(self) -> None:
        self.closed = True
        self._discord_web_session = None
        self._clear_badge_session()
        self.stop_all()
        self.stop_badge_completion()
        try:
            if self.tray_icon:
                self.tray_icon.stop()
        except Exception:
            pass
        try:
            if self._badge_login_process and self._badge_login_process.is_alive():
                self._badge_login_process.terminate()
        except Exception:
            pass

    def minimize_window(self) -> None:
        self.window.minimize()

    def toggle_maximize(self) -> None:
        try:
            if self.window_maximized:
                self.window.restore()
            else:
                self.window.maximize()
            self.window_maximized = not self.window_maximized
        except Exception:
            pass

    def close_window(self) -> None:
        try:
            self.window.destroy()
        except Exception:
            self.close()

    def move_window(self, dx: int, dy: int) -> None:
        try:
            self.window.move(int(self.window.x) + int(dx), int(self.window.y) + int(dy))
        except Exception:
            pass

    def _public_games(self) -> list[dict[str, Any]]:
        with self.lock:
            result = []
            for g in self.games:
                icon_hash = g.get("icon_hash") or g.get("icon")
                icon = (self.mina.DISCORD_ICON_URL.format(app_id=g.get("id"), icon_hash=icon_hash)
                        if icon_hash else str(g.get("icon_url") or ""))
                result.append({
                    "id": g.get("id"),
                    "name": g.get("_public_name") or g.get("name"),
                    "platform": (g.get("_platforms") or [None])[0],
                    "icon": icon,
                    "has_icon": bool(icon),
                })
            return result

    def _public_queue(self) -> list[dict[str, Any]]:
        with self.lock:
            return [{
                "id": g.get("id"),
                "name": g.get("_public_name") or g.get("name"),
                "running": str(g.get("id")) in self.active,
                "elapsed": int(max(0, time.monotonic() - self.active[str(g.get("id"))]["started_at"]))
                if str(g.get("id")) in self.active else 0,
            } for g in self.queue]

    def _sync_queue(self) -> None:
        self._evaluate("window.sb3Web.setQueue(%s)" % self._json(self._public_queue()))

    def _notify(self, message: str) -> None:
        self._evaluate("window.sb3Web.notify(%s)" % self._json(str(message)))

    def _evaluate(self, script: str) -> None:
        if self.closed:
            return
        try:
            self.window.evaluate_js(script)
        except Exception:
            pass

    @staticmethod
    def _json(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False)


def launch_web_ui() -> bool:
    if not webview or os.getenv("SB3_WEB_UI", "1") != "1":
        return False
    try:
        mp.freeze_support()
    except Exception:
        pass
    mina = _module()
    runtime_holder: dict[str, WebRuntime] = {}

    bridge = WebUiBridge(
        state_provider=lambda: runtime_holder["runtime"].bootstrap() if "runtime" in runtime_holder else {},
        on_refresh=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].refresh_library(),
        on_health=lambda full_check=True: runtime_holder["runtime"].health_check(full_check) if "runtime" in runtime_holder else {},
        on_check_updates=lambda: runtime_holder["runtime"].check_updates() if "runtime" in runtime_holder else {},
        on_save_language=lambda lang: runtime_holder["runtime"].save_language(lang) if "runtime" in runtime_holder else None,
        on_get_language=lambda: runtime_holder["runtime"].load_language() if "runtime" in runtime_holder else "en",
        on_save_theme=lambda theme: runtime_holder["runtime"].save_theme(theme) if "runtime" in runtime_holder else None,
        on_login=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].open_login(),
        on_support=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].open_support(),
        on_membership=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].refresh_membership(),
        on_logout=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].logout(),
        on_update=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].install_update(),
        on_cancel_update=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].cancel_update(),
        on_minimize=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].minimize_window(),
        on_maximize=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].toggle_maximize(),
        on_close_window=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].close_window(),
        on_move_window=lambda dx, dy: runtime_holder.get("runtime") and runtime_holder["runtime"].move_window(dx, dy),
        on_add=lambda game_id: runtime_holder.get("runtime") and runtime_holder["runtime"].add_to_queue(game_id),
        on_remove=lambda game_id: runtime_holder.get("runtime") and runtime_holder["runtime"].remove_from_queue(game_id),
        on_run=lambda game_id: runtime_holder.get("runtime") and runtime_holder["runtime"].run_quest(game_id),
        on_stop=lambda game_id: runtime_holder.get("runtime") and runtime_holder["runtime"].stop_quest(game_id),
        on_stop_all=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].stop_all(),
        on_badge_start=lambda options: runtime_holder["runtime"].start_badge_completion(options) if "runtime" in runtime_holder else {"ok": False, "error": "runtime_not_ready"},
        on_badge_estimate=lambda options: runtime_holder["runtime"].estimate_badge_completion(options) if "runtime" in runtime_holder else {"ok": False, "error": "runtime_not_ready"},
        on_badge_stop=lambda: runtime_holder.get("runtime") and runtime_holder["runtime"].stop_badge_completion(),
        on_discord_web_login=lambda: runtime_holder["runtime"].login_discord_web() if "runtime" in runtime_holder else {"ok": False, "error": "runtime_not_ready"},
        on_badge_login_state=lambda: runtime_holder["runtime"].badge_login_state() if "runtime" in runtime_holder else {"authenticated": False},
        on_check_account_badges=lambda: runtime_holder["runtime"].check_account_badges() if "runtime" in runtime_holder else {"ok": False, "error": "runtime_not_ready"},
        on_clear_badge_history=lambda: runtime_holder["runtime"].clear_badge_history() if "runtime" in runtime_holder else {"ok": False, "error": "runtime_not_ready"},
        on_clear_app_data_and_restart=lambda: runtime_holder["runtime"].clear_app_data_and_restart() if "runtime" in runtime_holder else {"ok": False, "error": "runtime_not_ready"},
    )

    def on_loaded() -> None:
        r = runtime_holder.get("runtime")
        if r:
            r.refresh_library()

    def create() -> None:
        window = webview.create_window(
            "SB3 Quest Completer",
            str(mina.resource_path("webui/index.html")),
            width=1180, height=826, min_size=(980, 646),
            frameless=True, easy_drag=False, transparent=True,
            js_api=bridge,
        )
        runtime = WebRuntime(window)
        runtime_holder["runtime"] = runtime
        runtime.start_tray()
        window.events.loaded += on_loaded
        window.events.closed += lambda: runtime.close()

    try:
        create()
        webview.start(debug=False)
        return True
    except Exception:
        r = runtime_holder.get("runtime")
        if r:
            r.close()
        return False
