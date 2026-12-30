# Safety Rules, Rollback & Recovery

## Why `pm uninstall -k --user 0` Is Safe

- Android's `/system` partition is read-only — **nothing is permanently flashed or deleted from firmware**.
- `--user 0` only uninstalls the app for the main user profile.
- Every removed app can be restored **instantly with no factory reset** using `cmd package install-existing <package.id>`.
- `pm disable-user --user 0` is even gentler and reversible via `pm enable <package.id>`.
- **Android 17 (API 37) note:** Google blocks unrooted `pm uninstall --user 0` on preinstalled **system** apps (`Failure [only root can delete system app for a particular user]`). Our scripts automatically switch system bloatware to `pm disable-user --user 0` on Android 17 (and fall back automatically at runtime if an Android 16 OEM build backports the same check), while keeping uninstall available for user-installed apps.

## Hard-Protected Categories (`profiles/protected-packages.json`)

Never uninstall or disable:
- Core OS (`android`, `com.android.systemui`, `com.android.settings`, `com.android.shell`, networking stack)
- Calling/SIM/SMS/Contacts (`com.android.phone`, `com.android.server.telecom`, `com.android.providers.*`, telephony stacks)
- Google Play Store, Google Play Services (`com.google.android.gms`), GSF, WebView, keyboards
- Indian UPI & government ID apps (`Google Pay`, `PhonePe`, `Paytm`, `BHIM`, `CRED`, `Amazon Pay`, `DigiLocker`, `mAadhaar`, `UMANG`, major banks)
- OEM Security Centers (`com.miui.securitycenter`, `com.coloros.safecenter`, `com.oplus.safecenter`, `com.vivo.safecenter`, `com.transsion.phonemaster`)
- `com.xiaomi.finddevice` (known MIUI/HyperOS bootloop trigger)
- The device's **only remaining HOME launcher**

## How to Undo / Restore

### Option 1 — Ask the AI Agent
Type: *"Undo / restore what we removed from my phone."*

### Option 2 — Helper Script
```bash
python scripts/restore.py --list
python scripts/restore.py --snapshot ~/.phone-cleaner-india/backups/<FILE>.snapshot.json --apply
```

### Option 3 — Standalone Script (Works Even Without Python or AI!)
Every applied plan writes directly beside the snapshot:
- Windows: `restore_<serial>_<timestamp>.bat` (double-click!)
- macOS / Linux: `bash restore_<serial>_<timestamp>.sh`

### Option 4 — Single Manual ADB Command
```bash
adb shell cmd package install-existing <package.id>   # if uninstalled
adb shell pm enable <package.id>                       # if disabled
adb shell settings put global private_dns_mode opportunistic   # reset DNS
```

## First Safe Test on an Old Phone (Recommended 5 Steps)

1. Run `python scripts/detect_device.py --doctor` and confirm your phone appears as `device` (not `unauthorized`).
2. Run a **read-only** scan + report: `python scripts/scan_phone.py --report old_phone.audit.md`.
3. Pick **1 single `safe` app** (e.g., `com.miui.msa.global` or `com.samsung.android.app.tips`) — run `apply_plan.py` in dry-run first, then `--apply` (with `"user_approved": true`). On Android 7 or older (SDK < 26), prefer `"action": "disable"`.
4. Immediately test restoring that 1 app with `python scripts/restore.py --snapshot <SNAPSHOT_PATH> --apply` (proves rollback works 100% on that phone model!).
5. Now run your full chosen cleanup plan, reboot once, verify calls/SMS/camera/Wi-Fi/UPI, and turn **off** USB Debugging.

## Worst-Case Recovery (If a Phone Ever Acts Weird After Cleaning)
1. Reconnect USB and run the generated `restore_*.bat` / `.sh` script.
2. Reboot the phone once.
3. If an app crashes after an `advanced` disable, re-enable that specific package with `adb shell pm enable <pkg>`.
4. Remind users to **disable USB Debugging** when done.
