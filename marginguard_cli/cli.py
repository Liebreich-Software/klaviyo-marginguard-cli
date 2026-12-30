"""Command-line entry point for klaviyo-marginguard-cli."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from .audit import DEFAULT_NEW_PROFILE_GRACE_DAYS, audit_csv_file, billing_window_status
from .pricing import KLAVIYO_EMAIL_TIERS, compute_savings


def _print_savings_human(s: dict[str, object]) -> None:
    print(f"Active profiles: {s['active_profiles_before']:,} -> {s['active_profiles_after']:,} (suppress {s['suppressible_profiles']:,})")
    print(f"Current tier:    <= {s['current_tier_max']:,} profiles @ ${s['current_tier_monthly_usd']:,}/mo ({s['current_tier_source']})")
    print(f"Target tier:     <= {s['target_tier_max']:,} profiles @ ${s['target_tier_monthly_usd']:,}/mo ({s['target_tier_source']})")
    print(f"Monthly savings: ${s['monthly_savings_usd']:,}/mo (${s['annual_savings_usd']:,}/yr)")
    if s["roi_multiple"] is not None:
        print(f"Net vs ${s['plan_usd_monthly']}/mo:  ${s['net_monthly_savings_usd']:,}/mo ({s['roi_multiple']}x ROI)")
    if s["profiles_to_next_tier_drop"]:
        print(
            f"Next tier drop:  suppress {s['profiles_to_next_tier_drop']:,} more profiles "
            f"to reach <= {s['next_lower_tier_max']:,} (${s['next_lower_tier_usd']:,}/mo)"
        )
    print(f"\nNote: {s['disclaimer']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="marginguard-cli",
        description="Read-only Klaviyo Email Plan tier-drop estimator & Apple MPP open-only auditor.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    est = sub.add_parser("estimate", help="Estimate tier-drop savings from active & suppressible profile counts.")
    est.add_argument("--profiles", type=int, required=True, help="Current billable active profiles.")
    est.add_argument("--suppress", type=int, required=True, help="Inactive profiles eligible for suppression.")
    est.add_argument("--plan-usd", type=int, default=29, help="Comparison tool cost per month in USD (default: 29).")
    est.add_argument("--json", action="store_true", help="Emit JSON output.")

    aud = sub.add_parser("audit-csv", help="Audit an exported profile CSV without printing or storing emails.")
    aud.add_argument("csv_file", help="Path to CSV export (email,created,suppressed,clicked_90d,site_90d,ordered_90d,opened_90d,vip).")
    aud.add_argument("--grace-days", type=int, default=DEFAULT_NEW_PROFILE_GRACE_DAYS, help="Protect profiles newer than N days.")
    aud.add_argument("--plan-usd", type=int, default=29, help="Comparison tool cost per month in USD.")
    aud.add_argument("--json", action="store_true", help="Emit JSON output.")

    win = sub.add_parser("window", help="Check whether a renewal timestamp is inside the 48h pre-billing window.")
    win.add_argument("period_end", help="ISO-8601 renewal timestamp (e.g. 2027-01-15T00:00:00Z).")
    win.add_argument("--lead-hours", type=int, default=48)
    win.add_argument("--json", action="store_true")

    sub.add_parser("tiers", help="Print the published US self-serve Klaviyo Email Plan tier table.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "tiers":
        print(f"{'MAX PROFILES':>14} {'USD/MO':>9} {'INCLUDED SENDS':>16}  SOURCE")
        for t in KLAVIYO_EMAIL_TIERS:
            print(f"{t.max_profiles:>14,} ${t.monthly_usd:>8,} {t.included_sends:>16,}  {t.verified_source}")
        return 0
    if args.cmd == "estimate":
        try:
            res = compute_savings(args.profiles, args.suppress, plan_usd=args.plan_usd)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            _print_savings_human(res)
        return 0
    if args.cmd == "audit-csv":
        res = audit_csv_file(args.csv_file, grace_days=args.grace_days, plan_usd=args.plan_usd)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Billable active: {res['active_profiles_billable']:,} (already suppressed skipped: {res['already_suppressed']:,})")
            print(f"Protected:       engaged={res['protected_engaged_click_site_order']:,}, vip={res['protected_vip']:,}, grace={res['protected_new_subscriber_grace']:,}")
            print(f"Apple MPP only:  {res['apple_mpp_open_only_flagged']:,} (Opened Email alone NEVER protects)")
            print(f"Suppressible:    {res['suppressible_count']:,}")
            print()
            _print_savings_human(res["savings"])
        return 0
    if args.cmd == "window":
        res = billing_window_status(args.period_end, lead_hours=args.lead_hours)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Status: {res['status']} (hours until renewal: {res['hours_until_renewal']})")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
