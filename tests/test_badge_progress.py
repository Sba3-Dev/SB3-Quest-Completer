import unittest

from science_client import ScienceClient
from webui.runtime import _badge_workload_plan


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
        self.assertEqual(by_type["time"]["batches"], 10)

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

        count = client.claim_playtime_batched(
            [{"id": str(i)} for i in range(10)],
            total_hours=5000,
            target_duration_seconds=0.0,
            progress_callback=lambda current, total: progress.append((current, total)),
        )

        self.assertEqual(count, 10)
        self.assertEqual(len(sent_events), 10)
        self.assertAlmostEqual(sum(events[1]["properties"]["duration_tracked_ms"] for events in sent_events) / 3_600_000, 5000)
        self.assertEqual(progress[-1], (10, 10))


if __name__ == "__main__":
    unittest.main()
