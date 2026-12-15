from __future__ import annotations

import json
import random
import time
import math
import hashlib
import uuid
import base64
from typing import Any, Callable

try:
    import requests
except ImportError:
    requests = None


SCIENCE_URL = "https://discord.com/api/v9/science"
ME_ANALYTICS_URL = "https://discord.com/api/v9/users/@me?with_analytics_token=true"
ME_URL = "https://discord.com/api/v9/users/@me"
HYPESQUAD_URL = "https://discord.com/api/v9/hypesquad/online"

DEFAULT_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)


class ScienceClient:
    def __init__(
        self,
        authorization: str,
        *,
        cookie: str = "",
        super_properties: str = "",
        fingerprint: str = "",
        user_agent: str = DEFAULT_BROWSER_UA,
    ) -> None:
        if not requests:
            raise RuntimeError("requests is required")
        self.authorization = authorization.strip()
        self.cookie = cookie.strip()
        self.super_properties = super_properties.strip()
        self.fingerprint = fingerprint.strip()
        self.user_agent = user_agent
        self.analytics_token: str | None = None
        self._session = requests.Session()
        self._init_sp()

    # ===== SP Decoding & Initialisation =====
    def _decode_sp(self) -> dict | None:
        if not self.super_properties:
            return None
        try:
            decoded = base64.b64decode(self.super_properties).decode('utf-8')
            result = json.loads(decoded)
            if isinstance(result, dict):
                return result
        except Exception:
            pass
        try:
            result = json.loads(self.super_properties)
            if isinstance(result, dict):
                return result
        except Exception:
            pass
        return None

    def _init_sp(self) -> None:
        sp_data = self._decode_sp()
        if not isinstance(sp_data, dict):
            return

        # 1) استخراج UA الحقيقي من البصمة (هذا هو الإصلاح الأهم)
        real_ua = sp_data.get("browser_user_agent")
        if real_ua and isinstance(real_ua, str) and len(real_ua) > 20:
            self.user_agent = real_ua

        # 2) حقن الحقول الناقصة (desktop fields) لطلبات /science
        if "launch_signature" not in sp_data:
            sp_data["launch_signature"] = "477bea01-90cb-422d-9a38-aaa66ed3e25e"
        if "client_launch_id" not in sp_data:
            sp_data["client_launch_id"] = str(uuid.uuid4())

        # 3) إعادة التشفير بـ Base64
        try:
            encoded = base64.b64encode(json.dumps(sp_data).encode('utf-8')).decode('utf-8')
            self.super_properties = encoded
        except Exception:
            pass

    # ===== Headers =====
    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": self.authorization,
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
            "Accept": "*/*",
            "Origin": "https://discord.com",
            "Referer": "https://discord.com/channels/@me",
            "X-Discord-Locale": "en-US",
            "X-Discord-Timezone": "Asia/Riyadh",
        }
        if self.super_properties:
            headers["X-Super-Properties"] = self.super_properties
        if self.fingerprint:
            headers["X-Fingerprint"] = self.fingerprint
        if self.cookie:
            headers["Cookie"] = self.cookie
        return headers

    # ===== Diagnostics =====
    def diagnose(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "ua": self.user_agent,
            "sp_len": len(self.super_properties),
            "fp_len": len(self.fingerprint),
            "cookie_len": len(self.cookie),
            "auth_ok": False,
            "analytics_ok": False,
            "error": None,
        }
        try:
            r = self._session.get(ME_URL, headers=self._headers(), timeout=15)
            result["auth_status"] = r.status_code
            result["auth_ok"] = r.status_code == 200
            if r.status_code == 401:
                result["error"] = "auth_401 (token rejected)"
            elif r.status_code == 403:
                result["error"] = "auth_403 (cloudflare or fingerprint)"
        except Exception as exc:
            result["error"] = f"auth_exception: {exc}"
            return result
        if result["auth_ok"]:
            try:
                self.fetch_analytics_token()
                result["analytics_ok"] = True
            except Exception as exc:
                result["error"] = str(exc)
        return result

    # ===== Core API =====
    def fetch_analytics_token(self) -> str:
        resp = self._session.get(ME_ANALYTICS_URL, headers=self._headers(), timeout=15)
        if resp.status_code == 401:
            raise RuntimeError("401 Unauthorized - token rejected (UA/SP mismatch?)")
        if resp.status_code == 403:
            raise RuntimeError("403 Forbidden - Cloudflare/session rejected")
        resp.raise_for_status()
        data = resp.json()
        token = data.get("analytics_token")
        if not token:
            raise RuntimeError("No analytics_token returned. Enable analytics in Privacy settings.")
        self.analytics_token = token
        return token

    def post_events(self, events: list[dict[str, Any]]) -> int:
        if not self.analytics_token:
            self.fetch_analytics_token()
        if not events:
            return 204
        payload = {"token": self.analytics_token, "events": events}
        for attempt in range(3):
            resp = self._session.post(
                SCIENCE_URL,
                headers=self._headers(),
                data=json.dumps(payload),
                timeout=20,
            )
            if resp.status_code in (200, 204):
                return resp.status_code
            elif resp.status_code == 429:
                time.sleep(random.uniform(3.0, 6.0))
                continue
            else:
                raise RuntimeError(f"science failed: HTTP {resp.status_code} -> {resp.text[:300]}")
        return 429

    # ===== Events =====
    @staticmethod
    def _generate_stable_fingerprint(app_id: str) -> str:
        return hashlib.md5(f"sb3_{app_id}_fp".encode()).hexdigest()

    @staticmethod
    def build_launch_and_heartbeat(
        application_id: str,
        *,
        duration_ms: int,
        started_at: int | None = None,
    ) -> list[dict[str, Any]]:
        now = int(time.time() * 1000)
        started = started_at or (now - duration_ms)
        fingerprint = ScienceClient._generate_stable_fingerprint(application_id)
        session_id = str(uuid.uuid4())

        launch_props = {
            "application_id": str(application_id),
            "client_track_timestamp": started,
            "client_send_timestamp": now,
            "duration_tracked_ms": 0,
            "executable_fingerprint": fingerprint,
            "client_heartbeat_session_id": session_id,
        }
        heartbeat_props = {
            "application_id": str(application_id),
            "client_track_timestamp": started,
            "client_send_timestamp": now,
            "duration_tracked_ms": int(duration_ms),
            "executable_fingerprint": fingerprint,
            "client_heartbeat_session_id": session_id,
        }
        return [
            {"type": "launch_game", "properties": launch_props},
            {"type": "running_game_heartbeat", "properties": heartbeat_props},
        ]

    # ===== Playtime =====
    def claim_playtime_batched(
        self,
        games: list[dict[str, Any]],
        *,
        total_hours: float,
        target_duration_seconds: float,
        progress_callback: Callable[[int, int], None] | None = None,
        game_callback: Callable[[str, float], None] | None = None,
        stop_check: Callable[[], bool] | None = None,
    ) -> int:
        if total_hours <= 0 or not games:
            return 0
        valid_games = [(g, str(g.get("id") or "")) for g in games if str(g.get("id") or "")]
        unique_games = list({app_id: g for g, app_id in valid_games}.values())
        if not unique_games:
            return 0

        started_time = time.monotonic()
        sent_hours = 0.0
        sent_events = 0
        chunk_size = 50

        while sent_hours < total_hours:
            if stop_check and stop_check():
                break
            events = []
            for _ in range(chunk_size):
                if sent_hours >= total_hours:
                    break
                game = random.choice(unique_games)
                app_id = str(game.get("id"))
                event_hours = random.uniform(10.0, 20.0)
                if sent_hours + event_hours > total_hours:
                    event_hours = total_hours - sent_hours
                duration_ms = int(event_hours * 3600 * 1000)
                events.extend(self.build_launch_and_heartbeat(app_id, duration_ms=duration_ms))
                if game_callback:
                    game_callback(app_id, event_hours)
                sent_hours += event_hours
                sent_events += 1
            if events:
                self.post_events(events)
                if progress_callback:
                    progress_callback(int(sent_hours), int(total_hours))
            if sent_hours < total_hours:
                elapsed_time = time.monotonic() - started_time
                remaining_ratio = (total_hours - sent_hours) / total_hours
                expected_remaining_time = target_duration_seconds * remaining_ratio
                remaining_chunks_estimate = max(1, (total_hours - sent_hours) / 15.0 / chunk_size)
                ideal_sleep = expected_remaining_time / remaining_chunks_estimate
                jitter = random.uniform(-0.2, 0.2) * ideal_sleep
                sleep_time = max(0.5, ideal_sleep + jitter)
                deadline = time.monotonic() + sleep_time
                while time.monotonic() < deadline:
                    if stop_check and stop_check():
                        break
                    time.sleep(0.1)
        return sent_events

    # ===== Variety =====
    def claim_variety_batched(
        self,
        games: list[dict[str, Any]],
        *,
        max_games: int = 100,
        target_duration_seconds: float = 30.0,
        progress_callback: Callable[[int, int], None] | None = None,
        stop_check: Callable[[], bool] | None = None,
    ) -> int:
        if not games:
            return 0
        target_games = games[:max_games]
        valid_games = [(g, str(g.get("id") or "")) for g in target_games if str(g.get("id") or "")]
        if not valid_games:
            return 0
        interval = max(1.0, target_duration_seconds / max(1, len(valid_games) - 1))
        started = time.monotonic()
        for index, (game, app_id) in enumerate(valid_games):
            if index > 0:
                deadline = started + (interval * index)
                while deadline > time.monotonic():
                    if stop_check and stop_check():
                        return index
                    time.sleep(min(0.1, deadline - time.monotonic()))
            if stop_check and stop_check():
                return index
            events = self.build_launch_and_heartbeat(app_id, duration_ms=60_000)
            self.post_events(events)
            if progress_callback:
                progress_callback(index + 1, len(valid_games))
        return len(valid_games)

    # ===== HypeSquad =====
    def set_hypesquad(self, house: str) -> bool:
        house_ids = {"Bravery": 1, "Brilliance": 2, "Balance": 3}
        house_id = house_ids.get(house)
        if not house_id:
            raise ValueError(f"Invalid HypeSquad house: {house}")
        resp = self._session.post(
            HYPESQUAD_URL,
            headers=self._headers(),
            data=json.dumps({"house_id": house_id}),
            timeout=15,
        )
        if resp.status_code not in (200, 204):
            raise RuntimeError(f"HypeSquad failed: HTTP {resp.status_code}")
        return True
