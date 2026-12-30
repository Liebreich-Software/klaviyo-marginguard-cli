from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone
from io import StringIO
from contextlib import redirect_stdout

from marginguard_cli.audit import audit_csv_rows, billing_window_status, is_apple_mpp_open_only
from marginguard_cli.cli import main
from marginguard_cli.pricing import compute_savings, tier_for_profiles


class MarginGuardCliTests(unittest.TestCase):
    def test_50k_tier_drop_math(self) -> None:
        res = compute_savings(50_000, 16_400, plan_usd=29)
        self.assertEqual(res["active_profiles_after"], 33_600)
        self.assertEqual(res["current_tier_monthly_usd"], 720)
        self.assertEqual(res["target_tier_monthly_usd"], 600)
        self.assertEqual(res["monthly_savings_usd"], 120)
        self.assertEqual(res["annual_savings_usd"], 1_440)
        self.assertEqual(res["roi_multiple"], 4.1)
        self.assertTrue(res["tier_dropped"])

    def test_same_tier_reports_gap_to_next_drop(self) -> None:
        res = compute_savings(50_000, 5_000, plan_usd=29)
        self.assertEqual(res["monthly_savings_usd"], 0)
        self.assertEqual(res["next_lower_tier_max"], 40_000)
        self.assertEqual(res["profiles_to_next_tier_drop"], 5_000)

    def test_negative_inputs_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tier_for_profiles(-1)
        with self.assertRaises(ValueError):
            compute_savings(10_000, -5)

    def test_apple_mpp_open_only_logic(self) -> None:
        self.assertTrue(
            is_apple_mpp_open_only(
                opened_recent=True,
                clicked_recent=False,
                active_on_site_recent=False,
                placed_order_recent=False,
            )
        )
        self.assertFalse(
            is_apple_mpp_open_only(
                opened_recent=True,
                clicked_recent=True,
                active_on_site_recent=False,
                placed_order_recent=False,
            )
        )

    def test_audit_csv_protects_real_signals_vip_and_grace(self) -> None:
        now = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
        rows = [
            {"email": "mpp@example.com", "created": "2025-01-01T00:00:00Z", "opened_90d": "true"},
            {"email": "click@example.com", "created": "2025-01-01T00:00:00Z", "opened_90d": "true", "clicked_90d": "yes"},
            {"email": "buyer@example.com", "created": "2025-01-01T00:00:00Z", "ordered_90d": "1"},
            {"email": "vip@example.com", "created": "2025-01-01T00:00:00Z", "vip": "true"},
            {"email": "new@example.com", "created": (now - timedelta(days=5)).isoformat()},
            {"email": "dead@example.com", "created": "2025-01-01T00:00:00Z"},
            {"email": "supp@example.com", "suppressed": "true"},
        ]
        res = audit_csv_rows(rows, grace_days=30, now=now)
        self.assertEqual(res["active_profiles_billable"], 6)
        self.assertEqual(res["already_suppressed"], 1)
        self.assertEqual(res["protected_engaged_click_site_order"], 2)
        self.assertEqual(res["protected_vip"], 1)
        self.assertEqual(res["protected_new_subscriber_grace"], 1)
        self.assertEqual(res["apple_mpp_open_only_flagged"], 1)
        self.assertEqual(res["suppressible_count"], 2)
        self.assertNotIn("mpp@example.com", json.dumps(res))

    def test_billing_window_48h(self) -> None:
        now = datetime(2026, 12, 30, 0, 0, tzinfo=timezone.utc)
        open_res = billing_window_status((now + timedelta(hours=36)).isoformat(), now=now)
        self.assertTrue(open_res["window_open"])
        self.assertEqual(open_res["status"], "SUPPRESS_NOW_WINDOW_OPEN")
        wait_res = billing_window_status((now + timedelta(hours=120)).isoformat(), now=now)
        self.assertFalse(wait_res["window_open"])
        self.assertEqual(wait_res["status"], "SCHEDULED_WAIT_FOR_48H_WINDOW")

    def test_cli_estimate_json(self) -> None:
        buf = StringIO()
        with redirect_stdout(buf):
            rc = main(["estimate", "--profiles", "50000", "--suppress", "16400", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["monthly_savings_usd"], 120)


if __name__ == "__main__":
    unittest.main()
