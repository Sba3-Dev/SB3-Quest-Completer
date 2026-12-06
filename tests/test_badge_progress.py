import unittest

from science_client import ScienceClient
from webui.bridge import WebUiBridge
from webui.runtime import BADGE_TIME_HOURS_PER_BATCH, WebRuntime, _badge_workload_plan, _normalize_badge_sections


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
        self.assertEqual(by_type["time"]["executable"], 5000)
        self.assertEqual(by_type["time"]["estimated_seconds"], 208.3)
        self.assertEqual(by_type["time"]["batches"], 625)
        self.assertEqual(BADGE_TIME_HOURS_PER_BATCH, 8)

    def test_plan_separates_requested_amount_from_available_capacity(self):
        plan = _badge_workload_plan(
            [{"type": "variety", "value": 5000}, {"type": "time", "value": 5000}],
            games_count=150,
            playtime_games_count=2,
        )
        by_type = {item["type"]: item for item in plan}

        self.assertEqual((by_type["variety"]["requested"], by_type["variety"]["executable"]), (5000, 100))
        self.assertEqual((by_type["time"]["requested"], by_type["time"]["executable"]), (5000, 5000))

    def test_plan_subtracts_already_earned_progress_from_goal(self):
        plan = _badge_workload_plan(
            [
                {"type": "time", "value": 5000, "earned": 1000},
                {"type": "variety", "value": 100, "earned": 25},
            ],
            games_count=150,
        )
        by_type = {item["type"]: item for item in plan}

        self.assertEqual((by_type["time"]["goal"], by_type["time"]["requested"], by_type["time"]["executable"]), (5000, 4000, 4000))
        self.assertEqual(by_type["time"]["estimated_seconds"], 166.7)
        self.assertEqual((by_type["variety"]["goal"], by_type["variety"]["requested"], by_type["variety"]["executable"]), (100, 75, 75))

    def test_custom_amount_below_earned_progress_is_still_an_additional_request(self):
        plan = _badge_workload_plan([{"type": "time", "value": 1, "earned": 1000}], games_count=1)

        self.assertEqual(plan[0]["requested"], 1)
        self.assertEqual(plan[0]["executable"], 1)

    def test_estimate_endpoint_returns_section_and_total_durations(self):
        runtime = object.__new__(WebRuntime)
        runtime._build_badge_plan = lambda _options: [
            {"type": "variety", "estimated_seconds": 10.0},
            {"type": "time", "estimated_seconds": 30.0},
        ]

        result = runtime.estimate_badge_completion({"sections": []})

        self.assertTrue(result["ok"])
        self.assertEqual(result["estimated_seconds"], 40.0)
        self.assertEqual([item["estimated_seconds"] for item in result["plan"]], [10.0, 30.0])

    def test_bridge_forwards_badge_estimate_request(self):
        bridge = WebUiBridge(on_badge_estimate=lambda options: {"ok": True, "received": options})

        result = bridge.estimate_badge_completion({"sections": [{"type": "variety", "value": 5}]})

        self.assertTrue(result["ok"])
        self.assertEqual(result["received"]["sections"][0]["value"], 5)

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

    def test_variety_progress_callback_excludes_failed_post(self):
        client = ScienceClient("offline-test")
        progress = []
        posts = 0

        def post_events(events):
            nonlocal posts
            posts += 1
            if posts == 3:
                raise RuntimeError("HTTP 500")
            return 204

        client.post_events = post_events
        with self.assertRaisesRegex(RuntimeError, "HTTP 500"):
            client.claim_variety_batched(
                [{"id": str(i)} for i in range(5)],
                max_games=5,
                target_duration_seconds=0.0,
                progress_callback=lambda current, total: progress.append((current, total)),
            )

        self.assertEqual(progress, [(1, 5), (2, 5)])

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

    def test_playtime_reuses_available_unique_games(self):
        client = ScienceClient("offline-test")
        sent_events = []
        used_games = []
        client.post_events = lambda events: sent_events.append(events) or 204

        count = client.claim_playtime_batched(
            [{"id": "same"}, {"id": "same"}],
            total_hours=29,
            target_duration_seconds=0.0,
            game_callback=lambda game_id, hours: used_games.append((game_id, hours)),
        )

        self.assertEqual(count, 2)
        self.assertEqual(len(sent_events), 2)
        self.assertEqual(used_games, [("same", 28.0), ("same", 1.0)])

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
            {"type": "time", "value": "5000", "earned": 1000},
            {"type": "variety", "value": "101"},
            {"type": "time", "value": "6000"},
            {"type": "time", "value": "0"},
            {"type": "time", "value": "2.5"},
        ])

        self.assertEqual(normalized, [
            {"type": "variety", "value": 1, "earned": 0},
            {"type": "variety", "value": 100, "earned": 0},
            {"type": "time", "value": 5000, "earned": 1000},
            {"type": "variety", "value": 101, "earned": 0},
            {"type": "time", "value": 6000, "earned": 0},
        ])


if __name__ == "__main__":
    unittest.main()
