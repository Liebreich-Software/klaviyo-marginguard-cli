"""Published US self-serve Klaviyo Email Plan tier ladder and savings math."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True)
class KlaviyoTier:
    max_profiles: int
    monthly_usd: int
    included_sends: int
    verified_source: str


KLAVIYO_EMAIL_TIERS: Final[tuple[KlaviyoTier, ...]] = (
    KlaviyoTier(250, 0, 500, "entry-free"),
    KlaviyoTier(500, 20, 5_000, "entry-self-serve"),
    KlaviyoTier(1_000, 30, 10_000, "entry-self-serve"),
    KlaviyoTier(1_500, 45, 15_000, "entry-self-serve"),
    KlaviyoTier(2_500, 60, 25_000, "entry-self-serve"),
    KlaviyoTier(5_000, 100, 50_000, "entry-self-serve"),
    KlaviyoTier(10_000, 150, 100_000, "published-2025-2026"),
    KlaviyoTier(15_000, 350, 150_000, "published-2025-2026"),
    KlaviyoTier(20_000, 375, 200_000, "published-2025-2026"),
    KlaviyoTier(25_000, 400, 250_000, "published-2025-2026"),
    KlaviyoTier(30_000, 500, 300_000, "published-2025-2026"),
    KlaviyoTier(40_000, 600, 400_000, "published-2025-2026"),
    KlaviyoTier(50_000, 720, 500_000, "published-2025-2026"),
    KlaviyoTier(75_000, 1_070, 750_000, "published-2025-2026"),
    KlaviyoTier(100_000, 1_380, 1_000_000, "published-2025-2026"),
    KlaviyoTier(150_000, 1_955, 1_500_000, "published-2025-2026"),
)

ENTERPRISE_MARGIN_RATE_PER_1K_USD: Final[float] = 13.0


def tier_for_profiles(active_profiles: int) -> KlaviyoTier:
    """Return the lowest Klaviyo Email Plan tier that covers active_profiles."""
    if active_profiles < 0:
        raise ValueError("active_profiles must be >= 0")
    for tier in KLAVIYO_EMAIL_TIERS:
        if active_profiles <= tier.max_profiles:
            return tier
    est_usd = round((active_profiles / 1_000) * ENTERPRISE_MARGIN_RATE_PER_1K_USD)
    return KlaviyoTier(
        max_profiles=active_profiles,
        monthly_usd=int(est_usd),
        included_sends=active_profiles * 10,
        verified_source="enterprise-estimate",
    )


def compute_savings(active_profiles: int, suppressible_profiles: int, plan_usd: int = 29) -> dict[str, object]:
    """Compute exact tier-drop monthly/annual savings and net ROI."""
    if active_profiles < 0:
        raise ValueError("active_profiles must be >= 0")
    if suppressible_profiles < 0:
        raise ValueError("suppressible_profiles must be >= 0")
    effective_suppress = min(suppressible_profiles, active_profiles)
    post_profiles = active_profiles - effective_suppress
    current_tier = tier_for_profiles(active_profiles)
    target_tier = tier_for_profiles(post_profiles)
    monthly_savings = max(0, current_tier.monthly_usd - target_tier.monthly_usd)
    annual_savings = monthly_savings * 12
    net_monthly = monthly_savings - plan_usd
    roi_multiple = round(monthly_savings / plan_usd, 1) if plan_usd > 0 else None

    next_lower: KlaviyoTier | None = None
    for idx, tier in enumerate(KLAVIYO_EMAIL_TIERS):
        if tier.max_profiles == current_tier.max_profiles and idx > 0:
            next_lower = KLAVIYO_EMAIL_TIERS[idx - 1]
            break
    gap_to_next_tier = max(0, post_profiles - next_lower.max_profiles) if next_lower is not None else 0

    return {
        "active_profiles_before": active_profiles,
        "suppressible_profiles": effective_suppress,
        "active_profiles_after": post_profiles,
        "current_tier_max": current_tier.max_profiles,
        "current_tier_monthly_usd": current_tier.monthly_usd,
        "current_tier_source": current_tier.verified_source,
        "target_tier_max": target_tier.max_profiles,
        "target_tier_monthly_usd": target_tier.monthly_usd,
        "target_tier_source": target_tier.verified_source,
        "monthly_savings_usd": monthly_savings,
        "annual_savings_usd": annual_savings,
        "plan_usd_monthly": plan_usd,
        "net_monthly_savings_usd": net_monthly,
        "roi_multiple": roi_multiple,
        "tier_dropped": target_tier.monthly_usd < current_tier.monthly_usd,
        "profiles_to_next_tier_drop": gap_to_next_tier if monthly_savings == 0 else 0,
        "next_lower_tier_max": next_lower.max_profiles if next_lower is not None else None,
        "next_lower_tier_usd": next_lower.monthly_usd if next_lower is not None else None,
        "disclaimer": (
            "Estimated using published US self-serve Klaviyo Email Plan tiers "
            "(confirm currency, Marketing Plan add-ons, and custom discounts inside Klaviyo Billing)."
        ),
    }
