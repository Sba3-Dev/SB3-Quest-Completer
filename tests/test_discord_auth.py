import tempfile
import threading
import unittest
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import mina
from webui.runtime import WebRuntime


class DiscordAuthPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.session_path = Path(self.temp_dir.name) / "discord_session.json"
        self.path_patch = patch.object(mina, "discord_session_file", return_value=self.session_path)
        self.path_patch.start()

    def test_legacy_app_data_folder_is_migrated_to_new_name(self):
        with tempfile.TemporaryDirectory() as root:
            legacy = Path(root) / "Sba3Dev"
            legacy.mkdir()
            (legacy / "discord_session.json").write_text('{"refresh_token":"kept"}', encoding="utf-8")
            with patch.dict(os.environ, {"LOCALAPPDATA": root}):
                current = mina.application_data_dir()

            self.assertEqual(current, Path(root) / "SB3 Quest Completer")
            self.assertEqual((current / "discord_session.json").read_text(encoding="utf-8"), '{"refresh_token":"kept"}')
            self.assertFalse(legacy.exists())

    def test_clear_app_data_removes_both_folder_names_and_schedules_restart(self):
        runtime = object.__new__(WebRuntime)
        with tempfile.TemporaryDirectory() as root:
            current = Path(root) / "SB3 Quest Completer"
            legacy = Path(root) / "Sba3Dev"
            current.mkdir()
            legacy.mkdir()
            (current / "settings.json").write_text("{}", encoding="utf-8")
            (legacy / "discord_session.json").write_text("{}", encoding="utf-8")
            runtime.mina = SimpleNamespace(
                application_data_dir=lambda: current,
                APP_DATA_DIR_NAME="SB3 Quest Completer",
                LEGACY_APP_DATA_DIR_NAME="Sba3Dev",
                __file__=mina.__file__,
            )
            runtime.badge_thread = Mock()
            runtime.badge_thread.is_alive.side_effect = [True, False]
            runtime.stop_badge_completion = Mock()
            runtime.close_window = Mock()
            with patch("webui.runtime.subprocess.Popen") as popen, patch("webui.runtime.threading.Timer") as timer:
                result = runtime.clear_app_data_and_restart()

            self.assertTrue(result["ok"])
            self.assertFalse(current.exists())
            self.assertFalse(legacy.exists())
            popen.assert_called_once()
            timer.assert_called_once()
            runtime.stop_badge_completion.assert_called_once()
            runtime.badge_thread.join.assert_called_once_with(timeout=5)

    def tearDown(self):
        self.path_patch.stop()
        self.temp_dir.cleanup()

    def _bare_web_runtime(self):
        runtime = object.__new__(WebRuntime)
        runtime.mina = mina
        runtime.lock = threading.RLock()
        runtime.queue = []
        runtime.active = {}
        runtime.health_state = {"status": "splash", "version": mina.VERSION}
        runtime.health_checked_at = 0.0
        runtime.health_busy = False
        runtime.startup_session_check_pending = True
        runtime.update_manifest_checked_at = 0.0
        runtime.auth_generation = 0
        runtime.login_busy = False
        return runtime

    def test_atomic_session_save_returns_success_and_round_trips(self):
        session = {"refresh_token": "refresh", "access_token": "access", "user": {"id": "123"}}
        self.assertTrue(mina.save_discord_session(session))
        self.assertEqual(mina.load_discord_session(), session)
        self.assertEqual(list(self.session_path.parent.glob("*.tmp")), [])

    def test_invalid_count_does_not_overwrite_existing_count(self):
        self.assertTrue(mina.save_discord_session({"refresh_token": "refresh", "user_count": 12}))
        self.assertFalse(mina.update_saved_discord_user_count(None))
        self.assertFalse(mina.update_saved_discord_user_count(True))
        self.assertFalse(mina.update_saved_discord_user_count(-1))
        self.assertEqual(mina.load_discord_session()["user_count"], 12)

    def test_valid_zero_is_distinguished_from_missing_count(self):
        self.assertIsNone(mina._normalized_user_count(None))
        self.assertEqual(mina._normalized_user_count(0), 0)
        self.assertTrue(mina.save_discord_session({"refresh_token": "refresh", "user_count": 12}))
        self.assertTrue(mina.update_saved_discord_user_count(0))
        self.assertEqual(mina.load_discord_session()["user_count"], 0)

    def test_session_check_retains_cached_count_if_worker_has_no_count(self):
        self.assertTrue(mina.save_discord_session({
            "refresh_token": "refresh", "access_token": "access", "user_count": 17,
            "user": {"id": "123", "username": "old"},
        }))
        response = {
            "ok": True, "member": True, "refresh_token": "refresh-new",
            "access_token": "access-new", "user_count": None,
            "user": {"id": "123", "username": "new"},
        }
        with patch.object(mina, "worker_json_post", return_value=response):
            self.assertEqual(mina.check_saved_discord_session(), (True, "ok"))
        saved = mina.load_discord_session()
        self.assertEqual(saved["user_count"], 17)
        self.assertEqual(saved["user"]["username"], "new")

    def test_webui_startup_forces_membership_check_and_routes_left_member_to_gate(self):
        runtime = self._bare_web_runtime()
        with patch("webui.runtime.requests", None), \
             patch.object(mina, "load_discord_session", return_value={"refresh_token": "refresh"}), \
             patch.object(mina, "check_saved_discord_session", return_value=(False, "not_in_guild")) as check:
            result = runtime.health_check()

        self.assertEqual(result["status"], "membership")
        self.assertEqual(result["reason"], "not_in_guild")
        check.assert_called_once_with(force_refresh=True)

    def test_webui_welcome_check_routes_logged_in_server_member_to_main(self):
        runtime = self._bare_web_runtime()
        with patch("webui.runtime.requests", None), \
             patch.object(mina, "load_discord_session", return_value={"refresh_token": "refresh"}), \
             patch.object(mina, "check_saved_discord_session", return_value=(True, "ok")) as check:
            result = runtime.health_check()

        self.assertEqual(result["status"], "main")
        self.assertEqual(result["reason"], "ok")
        check.assert_called_once_with(force_refresh=True)

    def test_webui_startup_does_not_bypass_membership_gate_when_check_has_network_error(self):
        runtime = self._bare_web_runtime()
        with patch("webui.runtime.requests", None), \
             patch.object(mina, "load_discord_session", return_value={"refresh_token": "refresh"}), \
             patch.object(mina, "check_saved_discord_session", return_value=(False, "network")) as check:
            result = runtime.health_check()

        self.assertEqual(result["status"], "membership")
        self.assertEqual(result["reason"], "network")
        check.assert_called_once_with(force_refresh=True)

    def test_membership_gate_rechecks_immediately_and_opens_tool_when_confirmed(self):
        runtime = self._bare_web_runtime()
        runtime.health_state = {"status": "membership", "version": mina.VERSION}
        runtime.health_checked_at = 100.0
        runtime.startup_session_check_pending = False
        with patch("webui.runtime.requests", None), \
             patch("webui.runtime.time.monotonic", return_value=101.0), \
             patch.object(mina, "load_discord_session", return_value={"refresh_token": "refresh"}), \
             patch.object(mina, "check_saved_discord_session", return_value=(True, "ok")) as check:
            result = runtime.health_check()

        self.assertEqual(result["status"], "main")
        check.assert_called_once_with(force_refresh=False)

    def test_membership_gate_reports_hold_instead_of_replaying_stale_state_during_check(self):
        runtime = self._bare_web_runtime()
        runtime.health_state = {"status": "membership", "version": mina.VERSION}
        runtime.health_busy = True
        with patch.object(mina, "check_saved_discord_session") as check:
            result = runtime.health_check()

        self.assertEqual(result, {"status": "hold", "reason": "check_in_progress"})
        check.assert_not_called()

    def test_opening_server_invite_invalidates_pre_click_membership_check(self):
        runtime = self._bare_web_runtime()
        runtime.health_state = {"status": "membership", "version": mina.VERSION}
        runtime.health_checked_at = 123.0
        generation = runtime.auth_generation
        with patch("webui.runtime.webbrowser.open_new_tab") as open_tab:
            runtime.open_support()

        self.assertEqual(runtime.auth_generation, generation + 1)
        self.assertEqual(runtime.health_checked_at, 0.0)
        open_tab.assert_called_once_with(mina.SUPPORT_DISCORD_URL)

    def test_membership_gate_stays_closed_when_recheck_has_network_error(self):
        runtime = self._bare_web_runtime()
        runtime.health_state = {"status": "membership", "version": mina.VERSION}
        runtime.health_checked_at = 100.0
        runtime.startup_session_check_pending = False
        with patch("webui.runtime.requests", None), \
             patch("webui.runtime.time.monotonic", return_value=104.0), \
             patch.object(mina, "load_discord_session", return_value={"refresh_token": "refresh"}), \
             patch.object(mina, "check_saved_discord_session", return_value=(False, "network")) as check:
            result = runtime.health_check()

        self.assertEqual(result["status"], "membership")
        self.assertEqual(result["reason"], "network")
        check.assert_called_once_with(force_refresh=False)

    def test_first_login_success_navigates_to_main_and_releases_login_state(self):
        runtime = self._bare_web_runtime()
        runtime.window = Mock()
        runtime.closed = False
        runtime.login_busy = True
        runtime.auth_generation = 7
        with patch.object(mina, "webview", None), \
             patch.object(mina, "discord_login", return_value=(True, "ok")), \
             patch.object(runtime, "refresh_library"), \
             patch.object(runtime, "refresh_user_count"):
            runtime._login_worker(7)

        self.assertEqual(runtime.health_state["status"], "main")
        self.assertFalse(runtime.login_busy)
        self.assertEqual(runtime.health_checked_at, 0.0)
        scripts = [call.args[0] for call in runtime.window.evaluate_js.call_args_list]
        self.assertTrue(any("showScreen('main')" in script for script in scripts))
        self.assertTrue(any("setLoginBusy(false)" in script for script in scripts))

    def test_discord_avatar_url_handles_animated_and_default_avatars(self):
        animated = WebRuntime._discord_avatar_url({"id": "123", "avatar": "a_hash"})
        self.assertEqual(animated, "https://cdn.discordapp.com/avatars/123/a_hash.gif?size=128")
        static = WebRuntime._discord_avatar_url({"id": "123", "avatar": "deadbeef"})
        self.assertEqual(static, "https://cdn.discordapp.com/avatars/123/deadbeef.png?size=128")
        default = WebRuntime._discord_avatar_url({"id": "123", "avatar": None})
        expected_index = (123 >> 22) % 6
        self.assertEqual(default, f"https://cdn.discordapp.com/embed/avatars/{expected_index}.png?size=128")


if __name__ == "__main__":
    unittest.main()
