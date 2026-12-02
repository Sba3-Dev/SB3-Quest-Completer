from __future__ import annotations

import json
import random
import time
import uuid
from typing import Any

try:
    import requests
except ImportError:
    requests = None


SCIENCE_URL = "https://discord.com/api/v9/science"
ME_ANALYTICS_URL = "https://discord.com/api/v9/users/@me?with_analytics_token=true"
DETECTABLE_URL = "https://discord.com/api/v10/applications/detectable"
HYPESQUAD_URL = "https://discord.com/api/v9/hypesquad/online"

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


class ScienceClient:
    def __init__(
        self,
        authorization: str,
        *,
        cookie: str = "",
        super_properties: str = "",
        user_agent: str = DEFAULT_UA,
    ) -> None:
        if not requests:
            raise RuntimeError("requests is required")
        self.authorization = authorization.strip()
        self.cookie = cookie.strip()
        self.super_properties = super_properties.strip()
        self.user_agent = user_agent
        self.analytics_token: str | None = None
        self._session = requests.Session()

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": self.authorization,
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
            "Accept": "*/*",
            "Origin": "https://discord.com",
            "Referer": "https://discord.com/channels/@me",
        }
        if self.super_properties:
            headers["X-Super-Properties"] = self.super_properties
        if self.cookie:
            headers["Cookie"] = self.cookie
        return headers

    def fetch_analytics_token(self) -> str:
        resp = self._session.get(ME_ANALYTICS_URL, headers=self._headers(), timeout=15)
        resp.raise_for_status()
        data = resp.json()
        token = data.get("analytics_token")
        if not token:
            raise RuntimeError(
                "No analytics_token returned. Enable "
                "'Use data to personalize my Discord experience' in Privacy settings."
            )
        self.analytics_token = token
        return token

    def post_events(self, events: list[dict[str, Any]]) -> int:
        if not self.analytics_token:
            self.fetch_analytics_token()
        payload = {"token": self.analytics_token, "events": events}
        resp = self._session.post(
            SCIENCE_URL,
            headers=self._headers(),
            data=json.dumps(payload),
            timeout=20,
        )
        if resp.status_code not in (200, 204):
            raise RuntimeError(f"science failed: HTTP {resp.status_code} -> {resp.text[:300]}")
        return resp.status_code

    @staticmethod
    def build_launch_and_heartbeat(
        application_id: str,
        *,
        duration_ms: int,
        started_at: int | None = None,
        executable_fingerprint: str | None = None,
    ) -> list[dict[str, Any]]:
        now = int(time.time() * 1000)
        started = started_at or (now - duration_ms)
        launch_props = {
            "application_id": str(application_id),
            "client_track_timestamp": started,
            "client_send_timestamp": now,
            "duration_tracked_ms": 0,
        }
        heartbeat_props = {
            "application_id": str(application_id),
            "client_track_timestamp": now,
            "client_send_timestamp": now,
            "duration_tracked_ms": int(duration_ms),
        }
        if executable_fingerprint:
            launch_props["executable_fingerprint"] = executable_fingerprint
            heartbeat_props["executable_fingerprint"] = executable_fingerprint
        return [
            {"type": "launch_game", "properties": launch_props},
            {"type": "running_game_heartbeat", "properties": heartbeat_props},
        ]

    def claim_playtime(
        self,
        games: list[dict[str, Any]],
        *,
        hours_per_game: float = 50.0,
        batch_size: int = 8,
        delay_range: tuple[float, float] = (0.35, 1.1),
    ) -> int:
        if not games:
            return 0
        duration_ms = int(hours_per_game * 3600 * 1000)
        success = 0
        for i in range(0, len(games), batch_size):
            chunk = games[i : i + batch_size]
            events: list[dict[str, Any]] = []
            for game in chunk:
                app_id = str(game.get("id") or game.get("application_id") or "")
                if not app_id:
                    continue
                events.extend(
                    self.build_launch_and_heartbeat(
                        app_id,
                        duration_ms=duration_ms,
                        executable_fingerprint=str(uuid.uuid4()),
                    )
                )
            if not events:
                continue
            self.post_events(events)
            success += 1
            time.sleep(random.uniform(*delay_range))
        return success

    def claim_playtime_batched(
        self,
        games: list[dict[str, Any]],
        *,
        total_hours: int,
        max_hours: int = 5000,
        max_seconds: float = 90.0,
        min_batch_seconds: float = 2.5,
    ) -> int:
        if not games or total_hours <= 0:
            return 0
        batch_duration = (total_hours / max_hours) * max_seconds
        batch_duration = max(min_batch_seconds, batch_duration)
        hours_per_game = total_hours / len(games)
        duration_ms = int(hours_per_game * 3600 * 1000)
        for game in games:
            app_id = str(game.get("id") or game.get("application_id") or "")
            if not app_id:
                continue
            events = self.build_launch_and_heartbeat(
                app_id,
                duration_ms=duration_ms,
                executable_fingerprint=str(uuid.uuid4()),
            )
            self.post_events(events)
            time.sleep(batch_duration)
        return len(games)

    def claim_variety_batched(
        self,
        games: list[dict[str, Any]],
        *,
        max_games: int = 100,
        max_seconds: float = 30.0,
        min_batch_seconds: float = 2.5,
    ) -> int:
        if not games:
            return 0
        target_games = games[:max_games]
        batch_duration = (len(target_games) / max_games) * max_seconds
        batch_duration = max(min_batch_seconds, batch_duration)
        for game in target_games:
            app_id = str(game.get("id") or game.get("application_id") or "")
            if not app_id:
                continue
            events = self.build_launch_and_heartbeat(
                app_id,
                duration_ms=60_000,
                executable_fingerprint=str(uuid.uuid4()),
            )
            self.post_events(events)
            time.sleep(batch_duration)
        return len(target_games)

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
            raise RuntimeError(f"HypeSquad failed: HTTP {resp.status_code} -> {resp.text[:300]}")
        return True