from __future__ import annotations

import json
import random
import time
import uuid
import math
from typing import Any, Callable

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
            "X-Discord-Locale": "en-US",
            "X-Discord-Timezone": "Asia/Riyadh",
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
        
        # هنا كان الخطأ: يجب أن يكون client_track_timestamp هو started وليس now
        heartbeat_props = {
            "application_id": str(application_id),
            "client_track_timestamp": started,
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
        total_hours: float,
        target_duration_seconds: float,
        hours_per_batch: float = 28.0,
        min_interval_seconds: float = 0.0,
        progress_callback: Callable[[int, int], None] | None = None,
        game_callback: Callable[[str, float], None] | None = None,
        stop_check: Callable[[], bool] | None = None,
    ) -> int:
        if total_hours <= 0 or hours_per_batch <= 0:
            return 0
        if not games:
            raise ValueError("No games are available for playtime")
        valid_games = [
            (game, str(game.get("id") or game.get("application_id") or ""))
            for game in games
        ]
        valid_games = [(game, app_id) for game, app_id in valid_games if app_id]
        if not valid_games:
            raise ValueError("No games are available for playtime")
        unique_games = []
        seen_ids = set()
        for game, app_id in valid_games:
            if app_id not in seen_ids:
                unique_games.append((game, app_id))
                seen_ids.add(app_id)
        if not unique_games:
            raise ValueError("No games are available for playtime")
        batch_count = max(1, math.ceil(total_hours / hours_per_batch))
        interval = max(min_interval_seconds, target_duration_seconds / max(1, batch_count - 1))
        started = time.monotonic()
        sent_hours = 0.0
        for index in range(batch_count):
            if index:
                deadline = started + interval * index
                while deadline > time.monotonic():
                    if stop_check and stop_check():
                        return index
                    time.sleep(min(0.1, deadline - time.monotonic()))
            if stop_check and stop_check():
                return index
            _game, app_id = unique_games[index % len(unique_games)]
            batch_hours = min(hours_per_batch, total_hours - sent_hours)
            duration_ms = int(batch_hours * 3600 * 1000)
            events = self.build_launch_and_heartbeat(
                app_id,
                duration_ms=duration_ms,
                executable_fingerprint=str(uuid.uuid4()),
            )
            self.post_events(events)
            sent_hours += batch_hours
            if game_callback:
                game_callback(app_id, batch_hours)
            if progress_callback:
                progress_callback(index + 1, batch_count)
        return batch_count

    def claim_variety_batched(
        self,
        games: list[dict[str, Any]],
        *,
        max_games: int = 100,
        target_duration_seconds: float = 30.0,
        min_interval_seconds: float = 0.0,
        progress_callback: Callable[[int, int], None] | None = None,
        stop_check: Callable[[], bool] | None = None,
    ) -> int:
        if not games:
            return 0
        target_games = games[:max_games]
        valid_games = [
            (game, str(game.get("id") or game.get("application_id") or ""))
            for game in target_games
        ]
        valid_games = [(game, app_id) for game, app_id in valid_games if app_id]
        if not valid_games:
            return 0
        interval = max(min_interval_seconds, target_duration_seconds / max(1, len(valid_games) - 1))
        started = time.monotonic()
        for index, (game, app_id) in enumerate(valid_games):
            if index:
                deadline = started + interval * index
                while deadline > time.monotonic():
                    if stop_check and stop_check():
                        return index
                    time.sleep(min(0.1, deadline - time.monotonic()))
            if stop_check and stop_check():
                return index
            events = self.build_launch_and_heartbeat(
                app_id,
                duration_ms=60_000,
                executable_fingerprint=str(uuid.uuid4()),
            )
            self.post_events(events)
            if progress_callback:
                progress_callback(index + 1, len(valid_games))
        return len(valid_games)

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
