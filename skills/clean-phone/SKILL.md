---
name: clean-phone
description: Safely detect, audit, debloat, free storage (WhatsApp/Telegram/APK/duplicates), block ads via Private DNS, audit sideloaded apps & OTP permissions, and restore any Android phone sold in India connected over USB (or Wireless Debugging) with zero root and automatic backups.
---

# Clean Phone (India Multi-Brand USB Workflow)

Follow this exact workflow whenever a user connects their phone via USB (or Wireless Debugging) and asks to clean, speed up, remove ads/bloatware, free storage, check privacy/malware, or undo changes.

> **Golden Rule:** Never delete or uninstall anything on the first step. Always **detect → scan → show dry-run preview → ask explicit approval → back up → apply → verify → print undo instructions**.

## Quick Checks Before Running (Including Local Repo Install)

0. If the user pasted this repository's link instead of opening a local copy:
   - Clone it into a clean folder (e.g., `~/phone-cleaner-india`) — or `git pull --ff-only` if already present — and run all commands from inside that folder. If `git` is unavailable, download and extract the repo ZIP archive.
   - Do **not** install any desktop app or third-party `pip` packages (all helper scripts are stdlib-only).
1. If the user says they have an **iPhone (iOS)**, explain clearly that Apple blocks USB/third-party cache clearing and system-app removal; give brief manual iOS storage/Safari tips and stop.
2. Check whether Python 3.10+ and `adb` are available:
   ```bash
   python scripts/detect_device.py --doctor
   ```
   - On Windows where `python` opens the Microsoft Store stub, try `py -3` or `uv run python`.
   - If **`adb` is missing**, help the user install it (one command, ask before running if needed):
     - Windows: `winget install Google.PlatformTools`
     - macOS: `brew install android-platform-tools`
     - Linux: `sudo apt install adb`
   - If **Python is missing**, switch seamlessly to [references/RAW_ADB_FALLBACK.md](references/RAW_ADB_FALLBACK.md).
3. If **no device** is shown or state is `unauthorized`, read [references/USB_DEBUGGING_SETUP.md](references/USB_DEBUGGING_SETUP.md) and walk the user through their exact brand's steps.

## Step 1 — Detect Connected Phone

Run:
```bash
python scripts/detect_device.py
```
Inspect the returned JSON: `serial`, `brand`, `model`, `brand_family`, `skin`, `android_version`, `is_india_variant`, `battery_percent`, `storage_free_bytes`, `launchers`.
- If multiple devices are connected, **ask the user which phone** to clean before continuing.
- If `battery_percent` is below 15%, recommend plugging into charge/USB before making changes.
- Check brand-specific gotchas in [references/BRAND_QUIRKS_INDIA.md](references/BRAND_QUIRKS_INDIA.md).

## Step 2 — Read-Only Full Audit

Run:
```bash
python scripts/scan_phone.py --serial <SERIAL> --summary --report audit.md
```
*(Use `--summary` so large WhatsApp/thumbnail file lists don't overflow AI context, while `--report audit.md` writes the full ready-to-present **3-Category Checklist**! Add `--find-duplicates` only when the user asks for duplicate photo/video cleanup.)*

This single read-only scan reports:
- **OS compatibility flags:** `private_dns_supported` (`false` on Android < 9), `old_android_note` (Android 6–7: prefer `disable`), `android17_note` (Android 17+: unrooted system-app `uninstall` is blocked — automatically switches to `disable-user`), and `advanced_protection_note` (Android 16+: keep screen unlocked for USB).
- **Bloatware & ads** matched against `profiles/*.json` (automatically filtered by `min_sdk`/`max_sdk` when set), grouped into `safe`, `recommended`, `advanced`, and hard-blocked `protected`.
- **Reclaimable storage**: WhatsApp & WhatsApp Business `.Statuses`, duplicate `Sent` media, `.Shared`/`.Thumbs` cache (**never `Databases/` or chat backups**), Telegram cache, leftover `.apk`/`.xapk`/`.apkm` installers in `Download/`, gallery `.thumbnails`, and large files (`>= 100 MB`, manual review only).
- **Privacy & ad-blocking**: Current Private DNS mode, sideloaded/non-Play-Store apps, and sensitive permissions (SMS/OTP, Call Log, Background Location, Contacts, Mic, Camera, Overlays via `dumpsys` + `appops`, and `ACCESS_LOCAL_NETWORK` on Android 17+) with UPI/banking/messaging apps clearly labeled.
- **Battery drain snapshot (read-only):** Top estimated battery-consuming UIDs/apps for manual review only.

## Step 3 — Present the 3-Category Checklist & Wait for User Selection (Hard Stop)

Before modifying anything, present a crisp summary table and checklist grouped into **exactly 3 categories** (matching the language the user wrote in!). If your interface supports an interactive multi-select checklist, present one; otherwise output numbered Markdown checkboxes (`- [ ]`):

1. **Phone summary:** Brand, model, UI skin, Android/SDK version, India variant, free storage, battery.
2. **`SAFE` (Checklist — `- [ ]`):** Ads, telemetry, spammy stores, sponsored lock-screen feeds, retail demos, and safe storage junk categories (with exact counts & MB/GB). Mark already-disabled apps clearly so the user doesn't waste time picking them.
3. **`RECOMMENDED` (Checklist — `- [ ]`):** Optional OEM browsers, media players, assistants, utilities, partner apps, plus optional Private DNS ad-blocking (`dns.adguard-dns.com` / Quad9 / Cloudflare / Off) and flagged sideloaded/permission reviews.
4. **`DO NOT TOUCH` (Locked — no checkboxes):** Hard-protected OS/telephony/Play Store/Play Services/UPI/banking/DigiLocker/mAadhaar/UMANG/WhatsApp/Security Centers/Find Device/last launcher, WhatsApp `Databases/` & chat backups, core media roots, plus `advanced` packages and large/duplicate files excluded by default.
5. Include each app's recognizable on-device name, package ID, proposed action (`uninstall` or `disable`), and plain-language impact — then ask the user to **check the items they want cleaned** (e.g., `"1, 3, 5"` or `"all SAFE"`), mention anything to leave untouched, or reply `cancel`.

**HARD STOP:** Do NOT assume approval, do NOT guess preferences, and do NOT pass `--apply` until the user explicitly selects from the checklist. Once they check their list, do all the heavy lifting automatically (Step 4–6)!

## Step 4 — Generate Plan JSON & Run Dry-Run Preview

Write the approved plan JSON into a temporary path outside git tracking (see [../../examples/plan.example.json](../../examples/plan.example.json) for a safe reference template; never commit temp plan files inside the repo). Put every app the user asked to leave untouched inside `"keep_packages"`, and set `"user_approved": true` **only after** Step 3 confirmation:

```json
{
  "serial": "<SERIAL>",
  "user_approved": true,
  "keep_packages": [
    "com.example.app_user_wants_to_keep"
  ],
  "debloat": [
    { "id": "com.miui.msa.global", "action": "uninstall" }
  ],
  "storage_paths": [
    "/sdcard/Download/old-app.apk"
  ],
  "trim_cache": false,
  "private_dns_preset": "adguard",
  "revoke_permissions": []
}
```

First run a dry-run preview:
```bash
python scripts/apply_plan.py --plan <TEMP_PLAN.json>
```
Verify zero unexpected `blocked` or `error` entries.

## Step 5 — Back Up & Execute Approved Changes

Only after the user explicitly confirmed in Step 3 (`"user_approved": true` is enforced in code when `--apply` is passed):
```bash
python scripts/apply_plan.py --plan <TEMP_PLAN.json> --apply
```
*(Add `--include-advanced --confirm-advanced` ONLY if the user explicitly approved specific `advanced` packages.)*

What `apply_plan.py` guarantees automatically:
- Re-checks `profiles/protected-packages.json` and active home launcher count before every command.
- Rejects any storage path outside `/sdcard/` or `/storage/emulated/0/`, any `..`, and any WhatsApp `Databases/` or `msgstore` backup path.
- Saves a timestamped JSON snapshot **and standalone `restore_*.bat` / `restore_*.sh` scripts** inside `~/.phone-cleaner-india/backups/` *before* removing or disabling a single package.
- Saves the previous Private DNS setting inside the snapshot before changing DNS.

Delete the temporary plan file after execution so the repo stays clean.

## Step 6 — Verify & Report Results

1. Re-run `python scripts/detect_device.py --serial <SERIAL>` to confirm updated free storage and confirm the device is still online and healthy.
2. Print a concise **Before → After report**:
   - Count of bloatware removed/disabled (plus any skipped/failed with honest error messages).
   - Storage freed (MB/GB).
   - Private DNS status (and note any sideloaded app needing manual uninstall).
   - **Exact backup snapshot path** + how to undo:
     - Ask the AI: *"Undo / restore my phone"* (or specific apps: `python scripts/restore.py --snapshot "<SNAPSHOT_PATH>" --packages pkg1,pkg2 --apply`)
     - Or run: `python scripts/restore.py --snapshot "<SNAPSHOT_PATH>" --apply`
     - Or double-click the generated `restore_*.bat` / run `restore_*.sh` (works even without Python!).
3. Remind the user to **turn off USB Debugging** (and Wireless Debugging) in Developer options when finished, and ask whether they want to keep the local repo folder (for future cleaning/undo) or remove it (leaving `~/.phone-cleaner-india/backups/` intact).

## On-Demand Reference Guides

Load only what the current task needs:
- Brand-specific quirks & Xiaomi/Samsung/Realme/Vivo/Tecno/Moto tips: [references/BRAND_QUIRKS_INDIA.md](references/BRAND_QUIRKS_INDIA.md)
- Safe WhatsApp/Telegram/APK/duplicate storage cleanup: [references/STORAGE_CLEANUP.md](references/STORAGE_CLEANUP.md)
- Private DNS, sideloaded APK & OTP permission audit: [references/PRIVACY_HARDENING.md](references/PRIVACY_HARDENING.md)
- Enabling USB / Wireless Debugging & Windows drivers: [references/USB_DEBUGGING_SETUP.md](references/USB_DEBUGGING_SETUP.md)
- Pre-resale / phone-exchange checklist (FRP/UPI/backup): [references/RESALE_PREP.md](references/RESALE_PREP.md)
- Regional-language safety glossary (Hindi/Hinglish/Tamil/Telugu/Bengali/Marathi): [references/REGIONAL_GLOSSARY.md](references/REGIONAL_GLOSSARY.md)
- Hard safety rules, bootloop recovery & undo: [references/SAFETY_AND_RECOVERY.md](references/SAFETY_AND_RECOVERY.md)
- Cleaning WITHOUT Python using raw ADB: [references/RAW_ADB_FALLBACK.md](references/RAW_ADB_FALLBACK.md)
