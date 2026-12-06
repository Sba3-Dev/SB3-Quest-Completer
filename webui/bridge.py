from __future__ import annotations

from typing import Any, Callable


class WebUiBridge:
    def __init__(
        self, *,
        state_provider: Callable[[], dict[str, Any]] | None = None,
        on_refresh: Callable[[], None] | None = None,
        on_health: Callable[[], dict[str, Any]] | None = None,
        on_check_updates: Callable[[], dict[str, Any]] | None = None,
        on_save_theme: Callable[[str], None] | None = None,
        on_save_language: Callable[[str], None] | None = None,
        on_get_language: Callable[[], str] | None = None,
        on_login: Callable[[], None] | None = None,
        on_support: Callable[[], None] | None = None,
        on_membership: Callable[[], None] | None = None,
        on_logout: Callable[[], None] | None = None,
        on_update: Callable[[], None] | None = None,
        on_cancel_update: Callable[[], None] | None = None,
        on_minimize: Callable[[], None] | None = None,
        on_maximize: Callable[[], None] | None = None,
        on_close_window: Callable[[], None] | None = None,
        on_move_window: Callable[[int, int], None] | None = None,
        on_add: Callable[[str], None] | None = None,
        on_remove: Callable[[str], None] | None = None,
        on_run: Callable[[str], None] | None = None,
        on_stop: Callable[[str], None] | None = None,
        on_stop_all: Callable[[], None] | None = None,
        on_badge_start: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        on_badge_estimate: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        on_badge_stop: Callable[[], None] | None = None,
        on_discord_web_login: Callable[[], dict[str, Any]] | None = None,
        on_badge_login_state: Callable[[], dict[str, Any]] | None = None,
        on_check_account_badges: Callable[[], dict[str, Any]] | None = None,
        on_clear_badge_history: Callable[[], dict[str, Any]] | None = None,
        on_clear_app_data_and_restart: Callable[[], dict[str, Any]] | None = None,
    ) -> None:
        self._state_provider = state_provider or (lambda: {})
        self._on_refresh = on_refresh
        self._on_health = on_health
        self._on_check_updates = on_check_updates
        self._on_save_theme = on_save_theme
        self._on_save_language = on_save_language
        self._on_get_language = on_get_language
        self._on_login, self._on_support = on_login, on_support
        self._on_membership, self._on_logout, self._on_update = on_membership, on_logout, on_update
        self._on_cancel_update = on_cancel_update
        self._on_minimize, self._on_maximize = on_minimize, on_maximize
        self._on_close_window, self._on_move_window = on_close_window, on_move_window
        self._on_add, self._on_remove = on_add, on_remove
        self._on_run, self._on_stop, self._on_stop_all = on_run, on_stop, on_stop_all
        self._on_badge_start = on_badge_start
        self._on_badge_estimate = on_badge_estimate
        self._on_badge_stop = on_badge_stop
        self._on_discord_web_login = on_discord_web_login
        self._on_badge_login_state = on_badge_login_state
        self._on_check_account_badges = on_check_account_badges
        self._on_clear_badge_history = on_clear_badge_history
        self._on_clear_app_data_and_restart = on_clear_app_data_and_restart

    def bootstrap(self) -> dict[str, Any]:
        return self._state_provider()

    def refresh_library(self) -> None:
        if self._on_refresh:
            self._on_refresh()

    def health_check(self, full_check: bool = True) -> dict[str, Any]:
        if self._on_health:
            v = self._on_health(full_check)
            return v if isinstance(v, dict) else {}
        return {}

    def check_updates(self) -> dict[str, Any]:
        if self._on_check_updates:
            v = self._on_check_updates()
            return v if isinstance(v, dict) else {}
        return {}

    def save_theme(self, theme: str) -> None:
        if self._on_save_theme and isinstance(theme, str):
            self._on_save_theme(theme)

    def save_language(self, lang: str) -> None:
        if self._on_save_language and isinstance(lang, str):
            self._on_save_language(lang)

    def get_language(self) -> str:
        if self._on_get_language:
            return self._on_get_language()
        return "en"

    def open_login(self) -> None:
        if self._on_login:
            self._on_login()

    def open_support(self) -> None:
        if self._on_support:
            self._on_support()

    def refresh_membership(self) -> dict[str, Any]:
        if self._on_membership:
            self._on_membership()
            return {"ok": True, "checking": True}
        return {"ok": False, "error": "not_implemented"}

    def logout(self) -> None:
        if self._on_logout:
            self._on_logout()

    def install_update(self) -> None:
        if self._on_update:
            self._on_update()

    def cancel_update(self) -> None:
        if self._on_cancel_update:
            self._on_cancel_update()

    def minimize_window(self) -> None:
        if self._on_minimize:
            self._on_minimize()

    def toggle_maximize(self) -> None:
        if self._on_maximize:
            self._on_maximize()

    def close_window(self) -> None:
        if self._on_close_window:
            self._on_close_window()

    def move_window(self, dx: int, dy: int) -> None:
        if self._on_move_window:
            try:
                self._on_move_window(int(dx), int(dy))
            except (TypeError, ValueError):
                pass

    def add_to_queue(self, game_id: str) -> None:
        if self._on_add and isinstance(game_id, str) and game_id.strip():
            self._on_add(game_id.strip())

    def remove_from_queue(self, game_id: str) -> None:
        if self._on_remove and isinstance(game_id, str) and game_id.strip():
            self._on_remove(game_id.strip())

    def run_quest(self, game_id: str) -> bool:
        if self._on_run and isinstance(game_id, str) and game_id.strip():
            return self._on_run(game_id.strip()) is not False
        return False

    def stop_quest(self, game_id: str) -> None:
        if self._on_stop and isinstance(game_id, str) and game_id.strip():
            self._on_stop(game_id.strip())

    def stop_all(self) -> None:
        if self._on_stop_all:
            self._on_stop_all()

    def start_badge_completion(self, options: dict[str, Any]) -> dict[str, Any]:
        if self._on_badge_start:
            return self._on_badge_start(options)
        return {"ok": False, "error": "not_implemented"}

    def estimate_badge_completion(self, options: dict[str, Any]) -> dict[str, Any]:
        if self._on_badge_estimate:
            return self._on_badge_estimate(options)
        return {"ok": False, "error": "not_implemented"}

    def stop_badge_completion(self) -> None:
        if self._on_badge_stop:
            self._on_badge_stop()

    def login_discord_web(self) -> dict[str, Any]:
        if self._on_discord_web_login:
            return self._on_discord_web_login()
        return {"ok": False, "error": "not_implemented"}

    def badge_login_state(self) -> dict[str, Any]:
        if self._on_badge_login_state:
            return self._on_badge_login_state()
        return {"authenticated": False}

    def check_account_badges(self) -> dict[str, Any]:
        if self._on_check_account_badges:
            return self._on_check_account_badges()
        return {"ok": False, "error": "not_implemented"}

    def clear_badge_history(self) -> dict[str, Any]:
        if self._on_clear_badge_history:
            return self._on_clear_badge_history()
        return {"ok": False, "error": "not_implemented"}

    def clear_app_data_and_restart(self) -> dict[str, Any]:
        if self._on_clear_app_data_and_restart:
            return self._on_clear_app_data_and_restart()
        return {"ok": False, "error": "not_implemented"}
