# klaviyo-marginguard-cli

Free, **Apache-2.0**, zero-dependency Python CLI for estimating **Klaviyo Email Plan tier-drop savings** and flagging **Apple Mail Privacy Protection (MPP) open-only ghost profiles** — read-only, strictly in RAM, **zero emails stored or printed**.

> Looking for the live hosted zero-persistence Klaviyo API audit, 48h pre-billing auto-suppression scheduler, HMAC Undo bundles, and Agency White-Label PDF Savings Receipts?
> Launch **[MarginGuard for Klaviyo](https://liebreichsoftware.com/tools/klaviyo-marginguard/)** (free instant waste audit, `$29/mo` Brand Solo, `$79/mo` Agency Pro).

---

## Install & Run (Stdlib Only — Python 3.10+)

```bash
pip install .
marginguard-cli estimate --profiles 50000 --suppress 16400
```

Example output:

```text
Active profiles: 50,000 -> 33,600 (suppress 16,400)
Current tier:    <= 50,000 profiles @ $720/mo (published-2025-2026)
Target tier:     <= 40,000 profiles @ $600/mo (published-2025-2026)
Monthly savings: $120/mo ($1,440/yr)
Net vs $29/mo:   $91/mo (4.1x ROI)
```

### Audit an Exported Profile CSV (Zero Persistence)

Expected columns (case-insensitive): `email,created,suppressed,clicked_90d,site_90d,ordered_90d,opened_90d,vip`

```bash
marginguard-cli audit-csv profiles.csv --grace-days 30
```

- **Apple MPP safe:** `opened_90d` alone NEVER protects a ghost profile from being flagged.
- **Revenue safe:** `clicked_90d`, `site_90d`, `ordered_90d`, `vip`, and profiles newer than `--grace-days` are ALWAYS protected.
- **Privacy safe:** raw email addresses are never echoed to stdout or written to disk.

### Other Subcommands

```bash
marginguard-cli tiers
marginguard-cli window 2027-01-15T00:00:00Z
```

---

## Live Hosted Version

- Product Page & Pricing: [liebreichsoftware.com/tools/klaviyo-marginguard/](https://liebreichsoftware.com/tools/klaviyo-marginguard/)
- Trust & Security Center: [liebreichsoftware.com/trust/](https://liebreichsoftware.com/trust/)

*Disclaimer: Tier estimates use published 2025–2026 US self-serve Klaviyo Email Plan list rates. Always verify exact currency, add-ons, and custom discounts inside Klaviyo Billing.*

## License

Licensed under the [Apache License 2.0](LICENSE).
