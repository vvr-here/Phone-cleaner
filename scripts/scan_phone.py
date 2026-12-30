#!/usr/bin/env python3
"""Read-only phone audit: bloatware, WhatsApp/storage junk, Private DNS, sideloads & permissions."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402

_WHATSAPP_ROOTS = (
    "/sdcard/Android/media/com.whatsapp/WhatsApp",
    "/sdcard/WhatsApp",
    "/sdcard/Android/media/com.whatsapp.w4b/WhatsApp Business",
    "/sdcard/WhatsApp Business",
)
_WHATSAPP_SENT_SUBDIRS = (
    "Media/WhatsApp Images/Sent",
    "Media/WhatsApp Video/Sent",
    "Media/WhatsApp Documents/Sent",
    "Media/WhatsApp Animated Gifs/Sent",
    "Media/WhatsApp Audio/Sent",
)
_WHATSAPP_CACHE_SUBDIRS = (".Shared", ".Thumbs")
_TELEGRAM_ROOTS = (
    "/sdcard/Android/data/org.telegram.messenger/files/Telegram/Telegram Images",
    "/sdcard/Android/data/org.telegram.messenger/files/Telegram/Telegram Video",
    "/sdcard/Android/data/org.telegram.messenger/files/Telegram/Telegram Documents",
    "/sdcard/Telegram/Telegram Images",
    "/sdcard/Telegram/Telegram Video",
)
_THUMB_ROOTS = (
    "/sdcard/DCIM/.thumbnails",
    "/sdcard/Pictures/.thumbnails",
    "/sdcard/Movies/.thumbnails",
)
_DUP_ROOTS = (
    "/sdcard/Download",
    "/sdcard/DCIM/Camera",
    "/sdcard/Pictures",
    "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images",
    "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Video",
)

_OEM_STORES = {
    "com.sec.android.app.samsungapps",
    "com.xiaomi.mipicks",
    "com.heytap.market",
    "com.vivo.appstore",
    "com.transsion.palmplay",
    "com.amazon.venezia",
}
_SIDELOAD_INSTALLERS = {
    "null",
    "com.android.packageinstaller",
    "com.google.android.packageinstaller",
    "com.android.shell",
    "com.whatsapp",
    "org.telegram.messenger",
    "com.android.chrome",
    "com.google.android.apps.nbu.files",
    "com.mi.android.globalFileexplorer",
}
_HIGH_PERMS = {
    "android.permission.READ_SMS": "Can read SMS including OTPs and banking alerts",
    "android.permission.RECEIVE_SMS": "Can intercept incoming SMS / OTP messages",
    "android.permission.READ_CALL_LOG": "Can read full call history",
    "android.permission.ACCESS_BACKGROUND_LOCATION": "Can track location continuously in background",
}
_MED_PERMS = {
    "android.permission.READ_CONTACTS": "Can read contacts list",
    "android.permission.RECORD_AUDIO": "Can record microphone audio",
    "android.permission.CAMERA": "Can access camera",
    "android.permission.SYSTEM_ALERT_WINDOW": "Can draw overlays over other apps",
    "android.permission.ACCESS_LOCAL_NETWORK": "Can scan and connect to local Wi-Fi/LAN devices (Android 17+)",
}
_TRUSTED_APP_TOKENS = (
    "whatsapp",
    "telegram",
    "signal",
    "phonepe",
    "paisa",
    "paytm",
    "bhim",
    "npci",
    "sbi",
    "hdfc",
    "icici",
    "axis",
    "kotak",
    "cred",
    "digilocker",
    "aadhaar",
    "umang",
    "truecaller",
    "maps",
    "uber",
    "ola",
    "swiggy",
    "zomato",
    "rapido",
    "instagram",
    "zoom",
    "meet",
)


def _list_files(adb: c.AdbRunner, serial: str, directory: str, max_depth: int = 3) -> list[tuple[str, int]]:
    try:
        safe_dir = c.validate_storage_path(directory)
    except ValueError:
        return []
    qdir = shlex.quote(safe_dir)
    cmd = (
        f"if [ -d {qdir} ]; then "
        f"find {qdir} -maxdepth {max_depth} -type f -exec stat -c '%s\t%n' {{}} + 2>/dev/null; "
        f"fi"
    )
    out = adb.shell(serial, cmd, timeout=45)
    found: list[tuple[str, int]] = []
    if out.ok and out.stdout.strip():
        for line in out.stdout.splitlines():
            if "\t" not in line:
                continue
            sz_s, path = line.strip().split("\t", 1)
            if sz_s.isdigit() and path.startswith(("/sdcard/", "/storage/emulated/0/")):
                if not c.is_protected_storage_path(path):
                    found.append((path, int(sz_s)))
        if found:
            return found

    # Fallback for older Android 6-7 toolbox builds lacking `stat -c` or returning unparseable lines
    if not out.ok or (out.stdout.strip() and not found):
        fb_cmd = (
            f"if [ -d {qdir} ]; then "
            f"find {qdir} -maxdepth {max_depth} -type f -exec ls -ln {{}} + 2>/dev/null; "
            f"fi"
        )
        fb = adb.shell(serial, fb_cmd, timeout=45)
        if fb.ok:
            for line in fb.stdout.splitlines():
                parts = line.split(None, 7)
                if len(parts) == 8 and parts[4].isdigit():
                    path = parts[7].strip()
                    if path.startswith(("/sdcard/", "/storage/emulated/0/")) and not c.is_protected_storage_path(path):
                        found.append((path, int(parts[4])))
    return found


def _hash_file(adb: c.AdbRunner, serial: str, path: str) -> str:
    safe_p = shlex.quote(c.validate_storage_path(path))
    out = adb.shell(serial, f"sha256sum {safe_p} 2>/dev/null || md5sum {safe_p} 2>/dev/null", timeout=20)
    return out.stdout.strip().split()[0] if out.ok and out.stdout.strip() else ""


def scan_bloat(adb: c.AdbRunner, device: dict[str, Any], profiles_dir: Path | None = None) -> tuple[list[str], list[dict[str, Any]]]:
    profiles = c.load_profiles(profiles_dir)
    matched_profs = c.match_profiles(device, profiles)
    installed = c.list_packages(adb, device["serial"])
    system_pkgs = c.list_packages(adb, device["serial"], "-s")
    disabled = c.list_packages(adb, device["serial"], "-d")
    launchers = set(device.get("launchers", []))

    sdk = int(device.get("sdk_version") or 0)
    seen: set[str] = set()
    matches: list[dict[str, Any]] = []
    for prof in matched_profs:
        for entry in prof.get("packages", []):
            pkg = entry["id"]
            if pkg in seen or pkg not in installed:
                continue
            min_sdk = entry.get("min_sdk")
            max_sdk = entry.get("max_sdk")
            if sdk > 0:
                if min_sdk is not None and sdk < int(min_sdk):
                    continue
                if max_sdk is not None and sdk > int(max_sdk):
                    continue
            seen.add(pkg)
            prot = c.get_protected_reason(pkg)
            if not prot and pkg in launchers and len(launchers) <= 1:
                prot = "Only installed HOME launcher"
            pref_action = entry.get("preferred_action", "uninstall")
            is_system = pkg in system_pkgs
            action_note = ""
            if sdk >= 37 and is_system and pref_action == "uninstall":
                pref_action = "disable"
                action_note = "Android 17 (API 37) blocks unrooted uninstall of system apps; using disable-user."
            matches.append(
                {
                    "id": pkg,
                    "label": entry["label"],
                    "tier": entry["tier"],
                    "category": entry["category"],
                    "profile_id": prof["id"],
                    "preferred_action": pref_action,
                    "action_note": action_note,
                    "is_system_app": is_system,
                    "description": entry["description"],
                    "impact": entry.get("impact", ""),
                    "india_specific": bool(entry.get("india_specific", False)),
                    "verified_models": entry.get("verified_models", []),
                    "last_verified": entry.get("last_verified", ""),
                    "disabled": pkg in disabled,
                    "protected_reason": prot,
                }
            )
    rank = {"safe": 0, "recommended": 1, "advanced": 2}
    matches.sort(key=lambda m: (rank.get(m["tier"], 9), m["category"], m["label"].lower()))
    return [p["id"] for p in matched_profs], matches


def scan_storage(
    adb: c.AdbRunner,
    serial: str,
    large_file_min_mb: int = 100,
    find_duplicates: bool = False,
) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(path: str, category: str, size: int, reason: str, auto_select: bool, dup_of: str = "") -> None:
        if path in seen or c.is_protected_storage_path(path):
            return
        seen.add(path)
        items.append(
            {
                "path": path,
                "category": category,
                "size_bytes": size,
                "size_human": c.format_bytes(size),
                "reason": reason,
                "auto_select": auto_select,
                "duplicate_of": dup_of,
            }
        )

    for root in _WHATSAPP_ROOTS:
        for path, size in _list_files(adb, serial, f"{root}/Media/.Statuses", max_depth=2):
            if not path.endswith(".nomedia"):
                add(path, "whatsapp_status", size, "Cached WhatsApp status media", True)
        for sub in _WHATSAPP_SENT_SUBDIRS:
            for path, size in _list_files(adb, serial, f"{root}/{sub}", max_depth=2):
                if not path.endswith(".nomedia"):
                    add(path, "whatsapp_sent", size, "WhatsApp Sent media copy", True)
        for sub in _WHATSAPP_CACHE_SUBDIRS:
            for path, size in _list_files(adb, serial, f"{root}/{sub}", max_depth=2):
                add(path, "whatsapp_cache", size, "WhatsApp temporary cache", True)

    for root in _TELEGRAM_ROOTS:
        for path, size in _list_files(adb, serial, root, max_depth=2):
            if not path.endswith(".nomedia"):
                add(path, "telegram_cache", size, "Telegram cloud-re-downloadable cache", True)

    min_bytes = max(1, large_file_min_mb) * 1024 * 1024
    for path, size in _list_files(adb, serial, "/sdcard/Download", max_depth=3):
        if path.lower().endswith((".apk", ".xapk", ".apkm")):
            add(path, "apk_installers", size, "Leftover downloaded APK installer", True)
        elif size >= min_bytes:
            add(path, "large_files", size, f"Large file (>= {large_file_min_mb} MB) — manual review", False)

    for root in _THUMB_ROOTS:
        for path, size in _list_files(adb, serial, root, max_depth=2):
            add(path, "thumbnails", size, "Gallery thumbnail cache (auto-regenerated)", True)

    if find_duplicates:
        by_size: dict[int, list[str]] = defaultdict(list)
        for root in _DUP_ROOTS:
            for path, size in _list_files(adb, serial, root, max_depth=2):
                if size >= 10 * 1024 and not path.endswith(".nomedia"):
                    by_size[size].append(path)
        for size, paths in by_size.items():
            if len(paths) < 2:
                continue
            seen_hash: dict[str, str] = {}
            for path in sorted(paths):
                digest = _hash_file(adb, serial, path)
                if not digest:
                    continue
                if digest in seen_hash:
                    add(path, "duplicates", size, f"Exact duplicate of {seen_hash[digest]}", False, seen_hash[digest])
                else:
                    seen_hash[digest] = path

    items.sort(key=lambda i: (not i["auto_select"], -i["size_bytes"], i["path"]))
    by_cat: dict[str, dict[str, Any]] = {}
    for it in items:
        bucket = by_cat.setdefault(it["category"], {"count": 0, "bytes": 0, "auto_select": it["auto_select"]})
        bucket["count"] += 1
        bucket["bytes"] += it["size_bytes"]
    for bucket in by_cat.values():
        bucket["human"] = c.format_bytes(bucket["bytes"])

    total = sum(i["size_bytes"] for i in items)
    auto_bytes = sum(i["size_bytes"] for i in items if i["auto_select"])
    return {
        "total_bytes": total,
        "total_human": c.format_bytes(total),
        "auto_selectable_bytes": auto_bytes,
        "auto_selectable_human": c.format_bytes(auto_bytes),
        "by_category": by_cat,
        "items": items,
    }


def scan_privacy(adb: c.AdbRunner, serial: str, max_apps: int = 80) -> dict[str, Any]:
    dns = c.get_private_dns(adb, serial)
    installers = c.list_packages_with_installers(adb, serial, third_party_only=True)
    sideloaded: list[dict[str, str]] = []
    untrusted_ids: set[str] = set()
    for pkg, inst in sorted(installers.items()):
        if inst == "com.android.vending":
            continue
        if inst in _OEM_STORES:
            level, note = "oem_store", "Installed from OEM app store"
        elif inst in _SIDELOAD_INSTALLERS:
            level, note = "untrusted", "Sideloaded outside Play Store — verify you trust this APK"
            untrusted_ids.add(pkg)
        else:
            level, note = "unknown", f"Installed by third-party source: {inst}"
        sideloaded.append({"package": pkg, "installer": inst, "trust_level": level, "note": note})

    rank = {"untrusted": 0, "unknown": 1, "oem_store": 2}
    sideloaded.sort(key=lambda s: (rank[s["trust_level"]], s["package"]))

    findings: list[dict[str, Any]] = []
    for pkg in sorted(installers)[:max_apps]:
        out = adb.shell(serial, f"dumpsys package {shlex.quote(pkg)}", timeout=20)
        if not out.ok:
            continue
        granted = {
            line.strip().split(":", 1)[0].strip()
            for line in out.stdout.splitlines()
            if "granted=true" in line and line.strip().startswith("android.permission.")
        }
        # Android 12+ often records SYSTEM_ALERT_WINDOW via appops instead of dumpsys runtime grants
        if "android.permission.SYSTEM_ALERT_WINDOW" not in granted:
            op_out = adb.shell(serial, f"appops get {shlex.quote(pkg)} SYSTEM_ALERT_WINDOW", timeout=10)
            if op_out.ok and re.search(r"SYSTEM_ALERT_WINDOW:\s*allow\b", op_out.stdout, re.IGNORECASE):
                granted.add("android.permission.SYSTEM_ALERT_WINDOW")
        is_side = pkg in untrusted_ids
        trusted = any(tok in pkg.lower() for tok in _TRUSTED_APP_TOKENS)
        for perm, reason in _HIGH_PERMS.items():
            if perm in granted:
                findings.append(
                    {
                        "package": pkg,
                        "permission": perm,
                        "severity": "high",
                        "reason": reason,
                        "is_sideloaded": is_side,
                        "is_trusted_category": trusted,
                    }
                )
        for perm, reason in _MED_PERMS.items():
            if perm in granted and (is_side or not trusted):
                findings.append(
                    {
                        "package": pkg,
                        "permission": perm,
                        "severity": "medium",
                        "reason": reason,
                        "is_sideloaded": is_side,
                        "is_trusted_category": trusted,
                    }
                )

    findings.sort(
        key=lambda f: (
            0 if f["is_sideloaded"] else 1,
            0 if f["severity"] == "high" else 1,
            1 if f["is_trusted_category"] else 0,
            f["package"],
            f["permission"],
        )
    )
    return {
        "private_dns": dns,
        "non_play_store_apps": sideloaded,
        "sensitive_permissions": findings,
    }


def scan_battery_drain(adb: c.AdbRunner, serial: str, limit: int = 8) -> list[dict[str, Any]]:
    """Read-only summary of top estimated battery-consuming UIDs/apps (manual review only)."""
    out = adb.shell(serial, "dumpsys batterystats --charged", timeout=20)
    if not out.ok or not out.stdout:
        return []
    rows: list[dict[str, Any]] = []
    # Matches typical lines like: "  u0a231: 142 ( cpu=80 wake=12 ... )" or "  Uid u0a231: 142 ( ..."
    pat = re.compile(
        r"^\s*(?:uid\s+)?(u0a\d+|[a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)+):\s*([0-9]+(?:\.[0-9]+)?)\b",
        re.IGNORECASE,
    )
    in_section = False
    for line in out.stdout.splitlines():
        if "Estimated power use" in line:
            in_section = True
            continue
        if in_section:
            if not line.strip():
                break
            m = pat.match(line)
            if m:
                try:
                    mah = float(m.group(2))
                except ValueError:
                    continue
                if mah > 0:
                    rows.append({"target": m.group(1), "estimated_mah": round(mah, 2)})
    rows.sort(key=lambda r: -r["estimated_mah"])
    return rows[:limit]


def render_markdown_report(report: dict[str, Any]) -> str:
    dev = report["device"]
    bloat = report["bloatware"]
    storage = report["storage"]
    priv = report["privacy"]
    batt = report.get("battery_drain", [])
    safe_items = [b for b in bloat if b["tier"] == "safe" and not b["protected_reason"]]
    rec_items = [b for b in bloat if b["tier"] == "recommended" and not b["protected_reason"]]
    protected_matches = [b for b in bloat if b["protected_reason"]]
    advanced = [b for b in bloat if b["tier"] == "advanced" and not b["protected_reason"]]
    dns = priv["private_dns"]
    dns_label = f"{dns['mode']} ({dns['specifier']})" if dns.get("specifier") else dns["mode"]

    lines = [
        f"# Phone Cleaning Checklist — {dev['brand']} {dev['model']}",
        "",
        f"- **Serial / Connection:** `{dev['serial']}` ({dev['connection_type']})",
        f"- **OS / Skin:** Android {dev['android_version']} (SDK {dev['sdk_version']}) | {dev['skin']}",
        f"- **India Variant:** {'Yes' if dev['is_india_variant'] else 'Not confirmed'} ({dev['region_code'] or 'unknown'})",
        f"- **Battery:** {dev['battery_percent']}% | **Free Storage:** {dev['storage_free_human']}",
        f"- **Matched Profiles:** {', '.join(report['matched_profiles'])}",
        "",
        "> **Nothing has been changed yet.** Check the items you want cleaned under **SAFE** and **RECOMMENDED**, then confirm. Everything under **DO NOT TOUCH** stays untouched.",
        "",
    ]
    if report.get("old_android_note"):
        lines += [f"> **Old Android Notice:** {report['old_android_note']}", ""]
    if report.get("android17_note"):
        lines += [f"> **Android 17 Notice:** {report['android17_note']}", ""]
    if report.get("advanced_protection_note"):
        lines += [f"> **USB Protection Notice:** {report['advanced_protection_note']}", ""]

    num = 1
    lines += [f"## 1. SAFE (Low Risk — Ads, Telemetry, Promo & Safe Junk) — {len(safe_items)} app(s)"]
    if safe_items:
        lines += ["| Check | # | App | Package ID | Action | State | Impact |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for b in safe_items:
            state = "already disabled" if b["disabled"] else "enabled"
            chk = "already off" if b["disabled"] else "- [ ]"
            lines.append(
                f"| {chk} | {num} | {b['label']} | `{b['id']}` | `{b['preferred_action']}` | {state} | {b['impact'] or b['description']} |"
            )
            num += 1
    else:
        lines.append("- None matched.")

    auto_storage = {k: v for k, v in sorted(storage["by_category"].items()) if v["auto_select"]}
    if auto_storage:
        lines += ["", f"### Safe Storage Junk ({storage['auto_selectable_human']})"]
        for cat, meta in auto_storage.items():
            lines.append(f"- [ ] `{cat}` — {meta['count']} item(s), {meta['human']}")

    lines += ["", f"## 2. RECOMMENDED (Optional — Check Only What You Do Not Use) — {len(rec_items)} app(s)"]
    if rec_items:
        lines += ["| Check | # | App | Package ID | Action | State | Impact |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for b in rec_items:
            state = "already disabled" if b["disabled"] else "enabled"
            chk = "already off" if b["disabled"] else "- [ ]"
            lines.append(
                f"| {chk} | {num} | {b['label']} | `{b['id']}` | `{b['preferred_action']}` | {state} | {b['impact'] or b['description']} |"
            )
            num += 1
    else:
        lines.append("- None matched.")

    lines += [
        "",
        "### Optional Privacy Checklist",
        f"- [ ] Switch Private DNS (`{dns_label}`) to `dns.adguard-dns.com` (AdGuard ad-blocking; reversible)"
        if report.get("private_dns_supported", True)
        else "- Private DNS unavailable on this Android version (requires Android 9+).",
        f"- Non-Play-Store apps to review manually: {len(priv['non_play_store_apps'])}",
        f"- Sensitive permissions flagged to review manually: {len(priv['sensitive_permissions'])}",
        "",
        "## 3. DO NOT TOUCH (Locked / Excluded by Default)",
        "",
        "- Core Android OS, telephony, SIM/SMS, Play Store, Play Services, UPI/banking/government ID apps (GPay, PhonePe, Paytm, BHIM, DigiLocker, mAadhaar, UMANG, major banks), WhatsApp, OEM Security Centers, `com.xiaomi.finddevice`, and last remaining HOME launcher.",
        "- WhatsApp `Databases/`, `Backups/`, `msgstore*`, and core media roots (`/sdcard/DCIM`, `/sdcard/Download`, `/sdcard/WhatsApp`, etc.).",
    ]
    for b in protected_matches:
        lines.append(f"- **Protected:** {b['label']} (`{b['id']}`) — {b['protected_reason']}")
    if advanced:
        lines.append(f"- **Excluded `advanced` packages ({len(advanced)}):** " + ", ".join(f"`{b['id']}`" for b in advanced))
    manual_storage = {k: v for k, v in sorted(storage["by_category"].items()) if not v["auto_select"]}
    for cat, meta in manual_storage.items():
        lines.append(f"- **Manual review only (`{cat}`):** {meta['count']} item(s), {meta['human']}")
    if batt:
        lines += ["", "## Battery Drain Snapshot (Read-Only, Manual Review)"]
        for row in batt:
            lines.append(f"- `{row['target']}` — ~{row['estimated_mah']} mAh")
    lines.append("")
    return "\n".join(lines)


def scan_full(
    adb: c.AdbRunner,
    serial: str | None = None,
    large_mb: int = 100,
    find_duplicates: bool = False,
    profiles_dir: Path | None = None,
) -> dict[str, Any]:
    device = c.detect_device_dict(adb, serial)
    matched_profile_ids, bloat = scan_bloat(adb, device, profiles_dir=profiles_dir)
    storage = scan_storage(adb, device["serial"], large_file_min_mb=large_mb, find_duplicates=find_duplicates)
    privacy = scan_privacy(adb, device["serial"])
    battery_drain = scan_battery_drain(adb, device["serial"])
    sdk = int(device.get("sdk_version") or 0)
    old_android_note = (
        "Android 7 or older detected (SDK < 26): prefer 'disable' over 'uninstall' because "
        "`install-existing` may not be available for instant reinstall."
        if 0 < sdk < 26
        else ""
    )
    android17_note = (
        "Android 17+ detected (SDK >= 37): unrooted `pm uninstall --user 0` is blocked on system apps "
        "('only root can delete system app'); system bloatware automatically switches to `pm disable-user --user 0`."
        if sdk >= 37
        else ""
    )
    advanced_protection_note = (
        "Android 16+ detected (SDK >= 36): if Advanced Protection / USB Protection is ON, keep the phone screen "
        "unlocked while connecting USB or it will block new ADB data connections."
        if sdk >= 36
        else ""
    )
    private_dns_supported = sdk == 0 or sdk >= 28
    return {
        "device": device,
        "matched_profiles": matched_profile_ids,
        "private_dns_supported": private_dns_supported,
        "old_android_note": old_android_note,
        "android17_note": android17_note,
        "advanced_protection_note": advanced_protection_note,
        "bloatware": bloat,
        "storage": storage,
        "privacy": privacy,
        "battery_drain": battery_drain,
    }


def main(argv: list[str] | None = None, adb: c.AdbRunner | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only full audit for Indian Android phones.")
    parser.add_argument("--serial", help="Target device serial.")
    parser.add_argument("--large-mb", type=int, default=100, help="Large file threshold in MB.")
    parser.add_argument("--find-duplicates", action="store_true", help="Hash and detect exact duplicate media.")
    parser.add_argument("--report", help="Optional path to export a Markdown 3-category checklist report (e.g., audit.md).")
    parser.add_argument("--summary", action="store_true", help="Omit individual storage file paths from stdout JSON for compact output.")
    parser.add_argument("--adb-path", help="Explicit path to adb binary.")
    args = parser.parse_args(argv)

    try:
        client = adb or c.AdbClient(args.adb_path)
        report = scan_full(client, args.serial, large_mb=args.large_mb, find_duplicates=args.find_duplicates)
        if args.report:
            report_path = Path(args.report)
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(render_markdown_report(report), encoding="utf-8")
            report["report_path"] = str(report_path)
        output_report = report
        if args.summary:
            output_report = {
                **report,
                "storage": {k: v for k, v in report["storage"].items() if k != "items"}
                | {"items_count": len(report["storage"]["items"])},
            }
        print(json.dumps(output_report, indent=2))
        return 0
    except (c.AdbError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
