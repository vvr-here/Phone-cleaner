# Contributing to Phone Cleaner India

Thank you for helping make Android phones cleaner, faster, and safer across India!

## Design Principles

- **One universal prompt only:** Do not add separate model-specific or tool-specific prompt/config files. Improve [PROMPT.md](PROMPT.md), [AGENTS.md](AGENTS.md), or [skills/clean-phone/SKILL.md](skills/clean-phone/SKILL.md) so every AI model benefits equally.
- **Zero bloat:** Do not add desktop GUIs, heavy build systems, or third-party runtime dependencies.

## Adding or Updating Brand Bloatware Profiles

1. Edit the matching file in `profiles/`:
   - `xiaomi-india.json` (Xiaomi / Redmi / POCO)
   - `samsung-india.json` (Samsung Galaxy)
   - `realme-oppo-oneplus-india.json` (Realme / OPPO / OnePlus)
   - `vivo-iqoo-india.json` (Vivo / iQOO)
   - `transsion-india.json` (Tecno / Infinix / itel)
   - `motorola-india.json` (Motorola)
   - `nothing-pixel-lava-india.json` (Nothing / CMF / Pixel / Lava / Micromax / HMD)
   - `common-india-bloat.json` (Cross-brand Meta/partner/optional Google stubs)
2. Follow `profiles/schema/profile.schema.json` (optional fields `min_sdk`, `max_sdk`, `verified_models`, and `last_verified` are supported and validated!):
   - `safe` — Pure ads, telemetry, spammy app stores, sponsored lockscreen feeds, retail demos.
   - `recommended` — Optional OEM browsers, media players, assistants, utilities with clear alternatives.
   - `advanced` — Cloud sync or gaming optimization services where disabling has real tradeoffs.
   - Never add anything from `profiles/protected-packages.json` (or any core OS, banking/UPI, India gov ID, Security Center, Find Device, dialer, SMS, keyboard, or launcher package).
3. Verify the exact package ID on a real phone:
   ```text
   adb shell pm list packages
   ```
4. Run validation and mock tests before opening a PR:
   ```bash
   python scripts/validate_profiles.py
   python -m unittest discover -s tests -v
   ```
