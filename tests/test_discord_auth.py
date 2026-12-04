import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import mina
from webui.runtime import WebRuntime


class DiscordAuthPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.session_path = Path(self.temp_dir.name) / "discord_session.json"
        self.path_patch = patch.object(mina, "discord_session_file", return_value=self.session_path)
        self.path_patch.start()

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

    def test_webui_startup_does_not_bypass_membership_gate_when_check_has_network_error(self):
        runtime = self._bare_web_runtime()
        with patch("webui.runtime.requests", None), \
             patch.object(mina, "load_discord_session", return_value={"refresh_token": "refresh"}), \
             patch.object(mina, "check_saved_discord_session", return_value=(False, "network")) as check:
            result = runtime.health_check()

        self.assertEqual(result["status"], "membership")
        self.assertEqual(result["reason"], "network")
        check.assert_called_once_with(force_refresh=True)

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
