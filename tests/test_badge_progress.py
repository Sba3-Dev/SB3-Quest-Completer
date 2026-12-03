import unittest

from science_client import ScienceClient
from webui.runtime import BADGE_TIME_HOURS_PER_BATCH, _badge_workload_plan, _normalize_badge_sections


class BadgeProgressTests(unittest.TestCase):
    def test_plan_uses_requested_rates_and_shortest_section_first(self):
        plan = _badge_workload_plan(
            [
                {"type": "time", "value": 5000},
                {"type": "variety", "value": 100},
                {"type": "hypesquad", "value": "Bravery"},
            ],
            games_count=150,
        )

        self.assertEqual([item["type"] for item in plan], ["hypesquad", "variety", "time"])
        by_type = {item["type"]: item for item in plan}
        self.assertEqual(by_type["variety"]["target"], 100)
        self.assertEqual(by_type["variety"]["estimated_seconds"], 10.0)
        self.assertEqual(by_type["variety"]["batches"], 10)
        self.assertEqual(by_type["time"]["target"], 5000)
        self.assertEqual(by_type["time"]["estimated_seconds"], 178.6)
        self.assertEqual(by_type["time"]["batches"], 179)
        self.assertEqual(BADGE_TIME_HOURS_PER_BATCH, 28)

    def test_variety_callback_counts_only_successful_posts(self):
        client = ScienceClient("offline-test")
        sent_events = []
        progress = []
        client.post_events = lambda events: sent_events.append(events) or 204

        count = client.claim_variety_batched(
            [{"id": str(i)} for i in range(100)],
            max_games=100,
            target_duration_seconds=0.0,
            progress_callback=lambda current, total: progress.append((current, total)),
        )

        self.assertEqual(count, 100)
        self.assertEqual(len(sent_events), 100)
        self.assertEqual(progress[-1], (100, 100))

    def test_playtime_callback_reports_confirmed_hours(self):
        client = ScienceClient("offline-test")
        sent_events = []
        progress = []
        client.post_events = lambda events: sent_events.append(events) or 204

        used_games = []
        count = client.claim_playtime_batched(
            [{"id": str(i)} for i in range(179)],
            total_hours=5000,
            target_duration_seconds=0.0,
            progress_callback=lambda current, total: progress.append((current, total)),
            game_callback=lambda game_id, hours: used_games.append((game_id, hours)),
        )

        self.assertEqual(count, 179)
        self.assertEqual(len(sent_events), 179)
        self.assertAlmostEqual(sent_events[0][1]["properties"]["duration_tracked_ms"] / 3_600_000, 28)
        self.assertAlmostEqual(sent_events[-1][1]["properties"]["duration_tracked_ms"] / 3_600_000, 16)
        self.assertAlmostEqual(sum(events[1]["properties"]["duration_tracked_ms"] for events in sent_events) / 3_600_000, 5000)
        self.assertEqual(progress[-1], (179, 179))
        self.assertEqual(len({game_id for game_id, _ in used_games}), 179)

    def test_playtime_requires_enough_unique_games(self):
        client = ScienceClient("offline-test")
        client.post_events = lambda events: 204
        with self.assertRaisesRegex(ValueError, "unique games"):
            client.claim_playtime_batched(
                [{"id": "same"}, {"id": "same"}],
                total_hours=29,
                target_duration_seconds=0.0,
            )

    def test_playtime_cancellation_stops_between_successful_batches(self):
        client = ScienceClient("offline-test")
        sent_events = []
        progress = []
        client.post_events = lambda events: sent_events.append(events) or 204
        checks = iter([False, False, True])

        count = client.claim_playtime_batched(
            [{"id": f"game-{i}"} for i in range(4)],
            total_hours=100,
            target_duration_seconds=0.0,
            progress_callback=lambda current, total: progress.append((current, total)),
            stop_check=lambda: next(checks),
        )

        self.assertEqual(count, 2)
        self.assertEqual(len(sent_events), 2)
        self.assertEqual(progress, [(1, 4), (2, 4)])

    def test_custom_badge_values_accept_positive_whole_numbers_beyond_preset_ranges(self):
        normalized = _normalize_badge_sections([
            {"type": "variety", "value": "1"},
            {"type": "variety", "value": "100"},
            {"type": "time", "value": "5000"},
            {"type": "variety", "value": "101"},
            {"type": "time", "value": "6000"},
            {"type": "time", "value": "0"},
            {"type": "time", "value": "2.5"},
        ])

        self.assertEqual(normalized, [
            {"type": "variety", "value": 1},
            {"type": "variety", "value": 100},
            {"type": "time", "value": 5000},
            {"type": "variety", "value": 101},
            {"type": "time", "value": 6000},
        ])


if __name__ == "__main__":
    unittest.main()
