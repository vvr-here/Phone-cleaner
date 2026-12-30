# Raw ADB Fallback (If the Laptop Has No Python)

If Python 3.10+ is not installed on the user's laptop, the AI agent can execute these exact safe `adb` commands directly while **still strictly honoring `profiles/protected-packages.json` and presenting the 3-category checklist (`SAFE` | `RECOMMENDED` | `DO NOT TOUCH`) with checkboxes (`- [ ]`) so the user chooses what to clean before removing anything**.

## 1. Check Connection & Detect Brand

Works in both Windows PowerShell and macOS/Linux Bash:
```text
adb devices -l
adb shell getprop ro.product.manufacturer
adb shell getprop ro.product.brand
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release
adb shell getprop ro.mi.os.version.name
adb shell getprop ro.miui.ui.version.name
adb shell getprop ro.build.version.oneui
adb shell getprop ro.build.version.oplusrom
adb shell getprop ro.vivo.os.version
adb shell getprop ro.csc.country_code
adb shell getprop ro.boot.hwc
adb shell df -h /data
```

## 2. List Installed Packages & Launchers

PowerShell:
```powershell
adb shell pm list packages | Sort-Object
adb shell pm list packages -i -3 | Sort-Object
adb shell cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.HOME
```

Bash / macOS / Linux:
```bash
adb shell pm list packages | sort
adb shell pm list packages -i -3 | sort
adb shell cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.HOME
```

Compare installed packages manually against the matching JSON file in `profiles/` and **cross-check every single candidate against `profiles/protected-packages.json`**.

## 3. Save a Backup List BEFORE Removing Anything

PowerShell:
```powershell
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
adb shell pm list packages | Out-File -Encoding utf8 "backup_packages_$ts.txt"
```

Bash:
```bash
ts=$(date +%Y%m%d_%H%M%S)
adb shell pm list packages > "backup_packages_${ts}.txt"
```

## 4. Remove / Disable Approved Packages (One by One)

```text
adb shell pm uninstall -k --user 0 <package.id>
adb shell pm disable-user --user 0 <package.id>
```

> **Android 17 (API 37) note:** If `pm uninstall -k --user 0` returns `Failure [only root can delete system app for a particular user]`, run `adb shell pm disable-user --user 0 <package.id>` instead and log `adb shell pm enable <package.id>` in your restore script.

**Immediately log every command executed** into a `restore_<timestamp>.bat` / `.sh` file with the matching undo line:
```text
adb shell cmd package install-existing <package.id>
adb shell pm enable <package.id>
```

## 5. Check / Set Private DNS Ad Blocking

```text
adb shell settings get global private_dns_mode
adb shell settings get global private_dns_specifier

# Apply AdGuard DNS (only after user approval):
adb shell settings put global private_dns_mode hostname
adb shell settings put global private_dns_specifier dns.adguard-dns.com

# Revert to default:
adb shell settings put global private_dns_mode opportunistic
```

## 6. Safe Storage Inspection (WhatsApp Chats Untouched!)

Never touch `Databases/` or `Backups/`. To inspect sizes only:
```text
adb shell du -sh "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/.Statuses" 2>/dev/null
adb shell du -sh "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images/Sent" 2>/dev/null
adb shell du -sh "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Video/Sent" 2>/dev/null
adb shell ls -lh /sdcard/Download/*.apk 2>/dev/null
adb shell du -sh /sdcard/DCIM/.thumbnails 2>/dev/null
```
Only delete specific approved files/subfolders with explicit user confirmation!
