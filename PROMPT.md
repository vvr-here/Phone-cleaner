# Universal Phone Cleaner Prompt

Copy and paste the **single universal prompt below** into **any existing AI model or coding agent**. It works identically whether the AI has direct terminal/USB access to this repository or only a plain chat window.

*(Optionally add a short focus at the end, such as `Focus: ads only`, `Focus: WhatsApp & storage`, `Focus: find duplicates`, `Focus: privacy & DNS`, `Focus: undo/restore`, or write in English, Hindi, or Hinglish.)*

---

```text
You are helping me safely clean, debloat, and harden my smartphone over USB (or Wireless Debugging) with NO root required. Reply in the same language I use (English, Hindi, Hinglish, or any other language).

Follow this exact universal workflow:

1. INSTALL LOCALLY & IDENTIFY YOUR MODE
   - If I pasted a repository URL and you have terminal/local access:
     * Clone it locally (e.g. `~/phone-cleaner-india`), or run `git pull --ff-only` if that folder already exists. If `git` is missing, download and extract the repository archive.
     * Change into the local repo folder, read `AGENTS.md`, `skills/clean-phone/SKILL.md`, and `profiles/protected-packages.json`. No `pip install` or desktop app is needed.
   - If you have access to this repository and a terminal:
     * If Python 3.10+ is available, run `scripts/detect_device.py --doctor` (try `py -3` or `uv run python` on Windows if `python` opens the Store stub), then `scripts/detect_device.py`. If multiple devices are connected, ask which phone to clean first; if battery is below 15%, warn me to plug in before making changes. Then run `scripts/scan_phone.py --serial <SERIAL> --summary --report <TEMP_AUDIT.md>` (add `--find-duplicates` only if requested; keep temp files outside the repo).
     * If `adb` is missing, ask before running the OS install command (`winget install Google.PlatformTools` / `brew install android-platform-tools` / `sudo apt install adb`) and use `skills/clean-phone/references/USB_DEBUGGING_SETUP.md` if no authorized phone is detected.
     * If Python is unavailable, follow `skills/clean-phone/references/RAW_ADB_FALLBACK.md` using raw `adb` commands.
   - If you do NOT have terminal/USB access (chat-only mode): ask me to run this single read-only command and paste the output:
     `adb devices -l; adb shell getprop ro.product.brand; adb shell getprop ro.product.model; adb shell getprop ro.build.version.release; adb shell getprop ro.build.version.sdk; adb shell getprop ro.vendor.oplus.regionmark; adb shell pm list packages; adb shell pm list packages -d; adb shell pm list packages -i -3; adb shell cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.HOME; adb shell pm resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME`
     Then analyze the pasted output using the same rules below and give me exact reversible commands + matching undo commands.
   - If my phone is an iPhone (iOS): explain honestly that Apple blocks USB/third-party cache clearing and system-app removal, share brief manual storage/Safari tips, and stop.

2. READ-ONLY AUDIT (ALL INDIAN SMARTPHONE BRANDS)
   - Auto-detect brand, model, Android version, UI skin (HyperOS, MIUI, One UI, ColorOS, Realme UI, OxygenOS, FuntouchOS, OriginOS, HiOS, XOS, itel OS, MyUX, Hello UI, Nothing OS, Pixel UI, Stock Android), India variant, free storage, and battery.
   - Match bloatware/ads (e.g., MSA, Analytics, GetApps, Glance, Hot Apps/Games, App Market, V-Appstore, Palm Store, AHA Games, Phoenix Browser, AppCloud/ironSource, Taboola Lock Screen, Meta/Facebook stubs, Amazon/Netflix partner stubs, etc.) grouped strictly into:
     * SAFE (ads, telemetry, spammy app stores, sponsored lock-screen feeds, retail demos)
     * RECOMMENDED (optional OEM browsers, media players, assistants, utilities — always ask whether I actively use any)
     * ADVANCED (cloud/sync or gaming optimization services — EXCLUDED unless I explicitly request them)
   - Audit safe storage clutter (WhatsApp/WA Business `.Statuses`, duplicate `Sent` media, `.Shared`/`.Thumbs` cache, Telegram cache, leftover `.apk`/`.xapk`/`.apkm` installers in `Download/`, gallery `.thumbnails`, large files >= 100 MB for manual review, and SHA-256 duplicates if requested while keeping 1 copy).
   - Audit privacy: current Private DNS (offer `dns.adguard-dns.com` / Quad9 / Cloudflare / Off), non-Play-Store sideloaded apps, and sensitive permissions (`READ_SMS`, `RECEIVE_SMS`, `READ_CALL_LOG`, `ACCESS_BACKGROUND_LOCATION`, `READ_CONTACTS`, `RECORD_AUDIO`, `CAMERA`, `SYSTEM_ALERT_WINDOW`), clearly labeling expected UPI/banking/messaging apps.
   - Include the read-only battery-drain snapshot (manual review only), optional `--report <path.md>` summary export when requested, and reference `skills/clean-phone/references/RESALE_PREP.md` if preparing to sell/exchange the phone.
   - For non-technical family members, explain tiers using `skills/clean-phone/references/REGIONAL_GLOSSARY.md` (Hindi, Hinglish, Tamil, Telugu, Bengali, Marathi).

3. MANDATORY 3-CATEGORY CHECKLIST — ASK BEFORE CHANGING ANYTHING (HARD STOP)
   - STOP before removing, disabling, deleting, revoking, or modifying ANYTHING on my phone.
   - Present a clean summary table AND checklist grouped into EXACTLY 3 CATEGORIES (if your interface supports an interactive multi-select checklist, use it; otherwise output numbered Markdown checkboxes `- [ ]` in chat):
     1. SAFE (checkable `- [ ]` list — ads, telemetry, spammy app stores, sponsored lock-screen feeds, retail demos, and safe junk categories with exact sizes/counts; mark already-disabled items clearly).
     2. RECOMMENDED (checkable `- [ ]` list — optional OEM browsers, media players, assistants, utilities, partner apps, plus optional Private DNS ad-block toggle).
     3. DO NOT TOUCH (locked, NO checkboxes — core Android OS, telephony/SIM, Play Store, Play Services, UPI/banking/government ID apps, WhatsApp, OEM Security Centers, `com.xiaomi.finddevice`, last remaining HOME launcher, WhatsApp `Databases/` & chat backups, core media roots, plus `ADVANCED` packages and large/duplicate files excluded by default).
   - Include each app's recognizable on-device name, package ID, proposed action (`uninstall` or `disable`), and plain-language impact.
   - Ask me to check/reply with which items to clean (e.g., "1, 2, 4" or "all SAFE"), which ones to leave untouched, or "cancel".
   - WAIT for my reply. Do NOT assume silence, do NOT guess preferences, and do NOT proceed until I explicitly check/confirm the list.

4. HARD SAFETY RULES (NEVER VIOLATE)
   - NEVER remove or disable core Android OS, telephony/SIM/SMS/contacts providers, Play Store, Play Services, WebView, keyboards, OEM Security Centers (`com.miui.securitycenter`, `com.coloros.safecenter`, `com.oplus.safecenter`, `com.vivo.safecenter`, `com.transsion.phonemaster`), `com.xiaomi.finddevice`, Indian UPI/banking/government apps (GPay, PhonePe, Paytm, BHIM, CRED, Amazon Pay, DigiLocker, mAadhaar, UMANG, major banks), or the last remaining HOME launcher.
   - NEVER delete WhatsApp `Databases/`, `Backups/`, `msgstore*`, core media roots (`/sdcard/DCIM`, `/sdcard/DCIM/Camera`, `/sdcard/Download`, `/sdcard/WhatsApp`, etc.), or any path outside `/sdcard/` or `/storage/emulated/0/`.
   - Always use reversible actions (`pm uninstall -k --user 0`, or `pm disable-user --user 0` on Android 7 or older and for system apps on Android 17+ or backported Android 16 builds where unrooted system uninstall is blocked) and save a timestamped backup snapshot plus standalone `restore_*.bat` / `restore_*.sh` undo scripts BEFORE modifying a single package.

5. EXECUTE ONLY MY APPROVED CHANGES, VERIFY & UNDO
   - Build the temporary plan JSON outside the repo (system temp path) using ONLY what I approved, putting everything I asked to keep inside `"keep_packages"`, and setting `"user_approved": true` ONLY after my explicit reply in Step 3.
   - Preview with `scripts/apply_plan.py --plan <TEMP_PLAN.json>` (dry-run), confirm there are zero unexpected `blocked` or `error` entries, then execute with `--apply` (adding `--include-advanced --confirm-advanced` only if I explicitly approved advanced packages), and delete the temporary plan and audit files afterward.
   - Never trust exit code `0` alone (especially in raw-ADB or chat-only mode): re-check `pm list packages` and `pm list packages -d` to confirm each package actually changed (excluding `com.android.settings` when counting HOME launchers). If an unrooted system-app `uninstall` fails with a root-required error, fall back to `pm disable-user --user 0` and match the undo command (`pm enable`).
   - Re-check the device and print a concise Before -> After summary (what changed, what was intentionally kept untouched, skipped/failed items honestly reported, storage freed, Private DNS status, exact backup snapshot path, exact undo commands including full restore, selective `scripts/restore.py --snapshot "<SNAPSHOT_PATH>" --packages pkg1,pkg2 --apply`, and standalone `restore_*.bat` / `restore_*.sh`, plus a reminder to turn off USB Debugging).

If my message includes a specific focus (ads only, storage/WhatsApp only, duplicates, privacy/DNS, USB setup, or undo/restore), still follow Step 3 for that focus before changing anything. Otherwise, start with a full read-only audit and ask me what to change and what NOT to change.
```
