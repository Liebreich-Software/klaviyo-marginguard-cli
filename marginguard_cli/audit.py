"""Read-only Apple MPP open-only detector & CSV profile waste auditor (zero persistence)."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .pricing import compute_savings

DEFAULT_PRE_CYCLE_HOURS = 48
DEFAULT_NEW_PROFILE_GRACE_DAYS = 30
TRUTHY = frozenset({"1", "true", "yes", "y", "t"})


def _parse_bool(raw: object) -> bool:
    return str(raw or "").strip().lower() in TRUTHY


def _parse_iso(value: str | None) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_apple_mpp_open_only(
    *,
    opened_recent: bool,
    clicked_recent: bool,
    active_on_site_recent: bool,
    placed_order_recent: bool,
) -> bool:
    """True when a profile shows Opened Email ONLY (Apple MPP decoy) without real intent signals."""
    return opened_recent and not (clicked_recent or active_on_site_recent or placed_order_recent)


def billing_window_status(
    period_end_iso: str | None,
    *,
    now: datetime | None = None,
    lead_hours: int = DEFAULT_PRE_CYCLE_HOURS,
) -> dict[str, Any]:
    """Check whether a timestamp sits inside the 48h pre-billing-cycle suppression window."""
    ref = now or datetime.now(timezone.utc)
    end_dt = _parse_iso(period_end_iso)
    if end_dt is None:
        return {
            "period_end": None,
            "hours_until_renewal": None,
            "window_open": False,
            "recommended_run_at": None,
            "status": "UNKNOWN_PERIOD_END",
        }
    delta_hours = (end_dt - ref).total_seconds() / 3600.0
    run_at = end_dt - timedelta(hours=lead_hours)
    if delta_hours <= 0:
        status = "RENEWAL_PASSED"
        window_open = False
    elif delta_hours <= lead_hours:
        status = "SUPPRESS_NOW_WINDOW_OPEN"
        window_open = True
    else:
        status = "SCHEDULED_WAIT_FOR_48H_WINDOW"
        window_open = False
    return {
        "period_end": end_dt.isoformat(),
        "hours_until_renewal": round(delta_hours, 1),
        "window_open": window_open,
        "recommended_run_at": run_at.isoformat(),
        "status": status,
    }


def audit_csv_rows(
    rows: Iterable[dict[str, Any]],
    *,
    grace_days: int = DEFAULT_NEW_PROFILE_GRACE_DAYS,
    plan_usd: int = 29,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Aggregate read-only CSV profile stats without outputting or storing raw email addresses.

    Expected columns (case-insensitive):
      email, created, suppressed, clicked_90d, site_90d, ordered_90d, opened_90d, vip
    """
    ref = now or datetime.now(timezone.utc)
    grace_cutoff = ref - timedelta(days=max(0, grace_days))

    active_billable = 0
    already_suppressed = 0
    protected_engaged = 0
    protected_vip = 0
    protected_grace = 0
    mpp_open_only = 0
    suppressible = 0

    for raw in rows:
        row = {str(k).strip().lower(): v for k, v in raw.items() if k is not None}
        if _parse_bool(row.get("suppressed")):
            already_suppressed += 1
            continue
        email = str(row.get("email") or "").strip()
        if "@" not in email:
            continue
        active_billable += 1

        if _parse_bool(row.get("vip")):
            protected_vip += 1
            continue
        created_dt = _parse_iso(str(row.get("created") or ""))
        if created_dt is not None and created_dt > grace_cutoff:
            protected_grace += 1
            continue

        clicked = _parse_bool(row.get("clicked_90d"))
        site = _parse_bool(row.get("site_90d"))
        ordered = _parse_bool(row.get("ordered_90d"))
        opened = _parse_bool(row.get("opened_90d"))

        if clicked or site or ordered:
            protected_engaged += 1
            continue

        if is_apple_mpp_open_only(
            opened_recent=opened,
            clicked_recent=clicked,
            active_on_site_recent=site,
            placed_order_recent=ordered,
        ):
            mpp_open_only += 1
        suppressible += 1

    return {
        "mode": "read_only_csv_audit",
        "grace_days": grace_days,
        "active_profiles_billable": active_billable,
        "already_suppressed": already_suppressed,
        "protected_engaged_click_site_order": protected_engaged,
        "protected_vip": protected_vip,
        "protected_new_subscriber_grace": protected_grace,
        "apple_mpp_open_only_flagged": mpp_open_only,
        "suppressible_count": suppressible,
        "savings": compute_savings(active_billable, suppressible, plan_usd=plan_usd),
        "privacy_guarantee": "Read-only RAM scan: zero API calls, zero raw emails printed or written.",
    }


def audit_csv_file(
    csv_path: str | Path,
    *,
    grace_days: int = DEFAULT_NEW_PROFILE_GRACE_DAYS,
    plan_usd: int = 29,
) -> dict[str, Any]:
    path = Path(csv_path)
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return audit_csv_rows(csv.DictReader(fh), grace_days=grace_days, plan_usd=plan_usd)
