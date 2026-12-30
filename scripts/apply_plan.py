#!/usr/bin/env python3
"""Safely preview (dry-run default) or apply an approved phone cleanup plan JSON."""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def _tier_map(profiles_dir: Path | None = None) -> dict[str, dict[str, Any]]:
    mapping: dict[str, dict[str, Any]] = {}
    for prof in c.load_profiles(profiles_dir):
        for entry in prof.get("packages", []):
            mapping.setdefault(entry["id"], {**entry, "profile_id": prof["id"]})
    return mapping


def _disable_succeeded(out: c.CommandOutput) -> bool:
    combined = f"{out.stdout}\n{out.stderr}".lower()
    if not out.ok:
        return False
    if any(bad in combined for bad in ("exception", "failure", "error:", "not allowed", "cannot disable")):
        return False
    return "disabled" in combined or "new state" in combined


def _uninstall_succeeded(out: c.CommandOutput) -> bool:
    combined = f"{out.stdout}\n{out.stderr}".lower()
    return out.ok and "success" in combined and "failure" not in combined


def execute_plan(
    adb: c.AdbRunner,
    plan: dict[str, Any],
    dry_run: bool = True,
    include_advanced: bool = False,
    confirm_advanced: bool = False,
    backup_dir: Path | None = None,
    profiles_dir: Path | None = None,
) -> dict[str, Any]:
    if not dry_run and plan.get("user_approved") is not True:
        raise ValueError(
            "Refusing --apply without explicit user approval ('user_approved': true). "
            "Ask the user what to change and what NOT to change first."
        )

    device = c.detect_device_dict(adb, plan.get("serial"))
    serial = device["serial"]
    installed = c.list_packages(adb, serial)
    system_pkgs = c.list_packages(adb, serial, "-s")
    disabled = c.list_packages(adb, serial, "-d")
    sdk_ver = int(device.get("sdk_version") or 0)
    remaining_launchers = set(device.get("launchers", []))
    tiers = _tier_map(profiles_dir)
    keep_packages = {str(p).strip() for p in plan.get("keep_packages", []) if str(p).strip()}

    results: dict[str, Any] = {
        "device": device,
        "dry_run": dry_run,
        "snapshot_path": None,
        "keep_packages": sorted(keep_packages),
        "debloat": [],
        "storage": [],
        "trim_cache": None,
        "private_dns": None,
        "revoke_permissions": [],
    }

    # 1. Validate debloat entries
    exec_pkgs: list[dict[str, Any]] = []
    for item in plan.get("debloat", []):
        pkg = str(item.get("id", "")).strip()
        action = str(item.get("action", "uninstall")).strip().lower()
        if not c.is_valid_package_id(pkg) or action not in ("uninstall", "disable"):
            results["debloat"].append({"id": pkg, "action": action, "status": "blocked", "reason": "Invalid package id or action"})
            continue
        if pkg in keep_packages:
            results["debloat"].append({"id": pkg, "action": action, "status": "kept", "reason": "User marked in keep_packages (do not change)"})
            continue
        if prot := c.get_protected_reason(pkg):
            results["debloat"].append({"id": pkg, "action": action, "status": "blocked", "reason": f"Protected package: {prot}"})
            continue
        meta = tiers.get(pkg, {})
        tier = str(meta.get("tier", item.get("tier", "unknown")))
        if tier == "advanced" and not (include_advanced and confirm_advanced):
            results["debloat"].append(
                {
                    "id": pkg,
                    "action": action,
                    "status": "skipped",
                    "reason": "Advanced tier requires both --include-advanced and --confirm-advanced",
                }
            )
            continue
        if pkg not in installed:
            results["debloat"].append({"id": pkg, "action": action, "status": "skipped", "reason": "Not installed on device"})
            continue
        if pkg in remaining_launchers:
            if len(remaining_launchers) <= 1:
                results["debloat"].append(
                    {"id": pkg, "action": action, "status": "blocked", "reason": "Refusing to remove the last remaining HOME launcher"}
                )
                continue
            remaining_launchers.discard(pkg)
        switched_from = ""
        note = ""
        if action == "uninstall" and sdk_ver >= 37 and pkg in system_pkgs:
            switched_from = "uninstall"
            action = "disable"
            note = "Android 17 (API 37) blocks unrooted uninstall of system apps; using disable-user instead."
        entry_rec: dict[str, Any] = {
            "id": pkg,
            "action": action,
            "tier": tier,
            "label": meta.get("label", pkg),
            "profile_id": meta.get("profile_id", ""),
            "previous_state": "disabled" if pkg in disabled else "enabled",
        }
        if switched_from:
            entry_rec["switched_from"] = switched_from
            entry_rec["note"] = note
        exec_pkgs.append(entry_rec)

    # 2. Validate storage paths
    exec_paths: list[str] = []
    for raw_path in plan.get("storage_paths", []):
        try:
            validated = c.validate_storage_path(str(raw_path))
        except ValueError as exc:
            results["storage"].append({"path": raw_path, "status": "blocked", "reason": str(exc)})
            continue
        if c.is_protected_storage_path(validated):
            results["storage"].append({"path": validated, "status": "blocked", "reason": "Protected WhatsApp backup/database path"})
            continue
        exec_paths.append(validated)

    # 3. Validate Private DNS
    dns_target: tuple[str, str] | None = None
    prev_dns: dict[str, str] | None = None
    if custom := plan.get("private_dns_custom"):
        host = str(custom).strip().lower()
        if not c.is_valid_hostname(host):
            results["private_dns"] = {"status": "blocked", "reason": f"Invalid DNS hostname: {custom!r}"}
        else:
            dns_target = ("hostname", host)
    elif preset := plan.get("private_dns_preset"):
        key = str(preset).strip().lower()
        if key not in c.DNS_PRESETS:
            results["private_dns"] = {"status": "blocked", "reason": f"Unknown DNS preset: {preset!r}"}
        else:
            dns_target = c.DNS_PRESETS[key]

    sdk_ver = int(device.get("sdk_version") or 0)
    if dns_target and 0 < sdk_ver < 28:
        results["private_dns"] = {
            "status": "unsupported",
            "reason": f"Private DNS requires Android 9 (API 28)+; device is SDK {sdk_ver}.",
        }
        dns_target = None

    # 4. Validate permission revocations
    exec_perms: list[dict[str, str]] = []
    for rp in plan.get("revoke_permissions", []):
        pkg = str(rp.get("package", "")).strip()
        perm = str(rp.get("permission", "")).strip()
        if not c.is_valid_package_id(pkg) or not c.is_valid_permission(perm):
            results["revoke_permissions"].append({"package": pkg, "permission": perm, "status": "blocked", "reason": "Invalid package or permission"})
            continue
        if pkg in keep_packages:
            results["revoke_permissions"].append({"package": pkg, "permission": perm, "status": "kept", "reason": "User marked in keep_packages (do not change)"})
            continue
        if prot := c.get_protected_reason(pkg):
            results["revoke_permissions"].append({"package": pkg, "permission": perm, "status": "blocked", "reason": f"Protected package permission refused: {prot}"})
            continue
        exec_perms.append({"package": pkg, "permission": perm})

    do_trim_cache = bool(plan.get("trim_cache", False))

    # Dry-run returns full preview without mutating phone or creating snapshot
    if dry_run:
        for p in exec_pkgs:
            results["debloat"].append({**p, "status": "dry_run"})
        for path in exec_paths:
            results["storage"].append({"path": path, "status": "dry_run"})
        if do_trim_cache:
            results["trim_cache"] = {"status": "dry_run", "command": "pm trim-caches 999999999999"}
        if dns_target:
            results["private_dns"] = {"mode": dns_target[0], "specifier": dns_target[1], "status": "dry_run"}
        for rp in exec_perms:
            results["revoke_permissions"].append({**rp, "status": "dry_run"})
        return results

    # Save backup snapshot + standalone .bat/.sh BEFORE making any change
    if dns_target:
        prev_dns = c.get_private_dns(adb, serial)
    snap_path: Path | None = None
    if exec_pkgs or dns_target or exec_perms:
        snap_path = c.save_snapshot(
            device,
            exec_pkgs,
            backup_dir=backup_dir,
            previous_dns=prev_dns,
            revoked_permissions=exec_perms,
        )
        results["snapshot_path"] = str(snap_path)

    fallback_updated = False
    for p in exec_pkgs:
        safe_pkg = shlex.quote(p["id"])
        if p["action"] == "uninstall":
            out = adb.shell(serial, f"pm uninstall -k --user 0 {safe_pkg}", timeout=30)
            ok = _uninstall_succeeded(out)
            combined = f"{out.stdout}\n{out.stderr}".lower()
            # Android 17 (or backported Android 16 OEM builds) block unrooted system uninstall:
            if not ok and "only root can delete system app" in combined:
                fb = adb.shell(serial, f"pm disable-user --user 0 {safe_pkg}", timeout=30)
                if _disable_succeeded(fb):
                    p["switched_from"] = "uninstall"
                    p["action"] = "disable"
                    p["note"] = "Fallback to disable-user after OS blocked unrooted system uninstall."
                    fallback_updated = True
                    out = fb
                    ok = True
        else:
            out = adb.shell(serial, f"pm disable-user --user 0 {safe_pkg}", timeout=30)
            ok = _disable_succeeded(out)
        results["debloat"].append(
            {
                **p,
                "status": "ok" if ok else "error",
                "output": (out.stdout or out.stderr).strip(),
            }
        )

    # Post-check real device state so we never falsely report "ok" when an OEM ignores pm commands
    if exec_pkgs:
        after_installed = c.list_packages(adb, serial)
        after_disabled = c.list_packages(adb, serial, "-d")
        for rec in results["debloat"]:
            if rec.get("status") != "ok":
                continue
            pkg = rec["id"]
            if rec["action"] == "disable" and pkg not in after_disabled:
                rec["status"] = "error"
                rec["note"] = "Package is still enabled after pm disable-user (OEM may block disabling; try uninstall or check Developer options)."
            elif rec["action"] == "uninstall" and pkg in after_installed:
                rec["status"] = "error"
                rec["note"] = "Package is still installed for user 0 after pm uninstall."

    # Keep snapshot & standalone restore scripts accurate if runtime fallback switched uninstall -> disable
    if fallback_updated and snap_path is not None:
        base_name = snap_path.name.removesuffix(".snapshot.json")
        c.write_restore_artifacts(
            snap_path.parent,
            base_name,
            device,
            exec_pkgs,
            previous_dns=prev_dns,
            revoked_permissions=exec_perms,
        )

    for path in exec_paths:
        out = adb.shell(serial, f"rm -rf -- {shlex.quote(path)}", timeout=30)
        results["storage"].append(
            {"path": path, "status": "ok" if out.ok else "error", "output": (out.stdout or out.stderr).strip()}
        )

    if do_trim_cache:
        out = adb.shell(serial, "pm trim-caches 999999999999", timeout=30)
        results["trim_cache"] = {
            "status": "ok" if out.ok else "error",
            "output": (out.stdout or out.stderr).strip(),
        }

    if dns_target:
        mode, spec = dns_target
        out1 = adb.shell(serial, f"settings put global private_dns_mode {shlex.quote(mode)}", timeout=10)
        ok = out1.ok
        err = out1.stderr.strip()
        if ok and mode == "hostname" and spec:
            out2 = adb.shell(serial, f"settings put global private_dns_specifier {shlex.quote(spec)}", timeout=10)
            ok = out2.ok
            err = out2.stderr.strip()
        results["private_dns"] = {"mode": mode, "specifier": spec, "status": "ok" if ok else "error", "output": err}

    for rp in exec_perms:
        out = adb.shell(serial, f"pm revoke {shlex.quote(rp['package'])} {shlex.quote(rp['permission'])}", timeout=15)
        results["revoke_permissions"].append(
            {**rp, "status": "ok" if out.ok else "error", "output": (out.stdout or out.stderr).strip()}
        )

    return results


def main(argv: list[str] | None = None, adb: c.AdbRunner | None = None) -> int:
    parser = argparse.ArgumentParser(description="Preview or execute an approved cleanup plan JSON.")
    parser.add_argument("--plan", required=True, help="Path to plan JSON file.")
    parser.add_argument("--apply", action="store_true", help="Apply changes (default is dry-run).")
    parser.add_argument("--include-advanced", action="store_true", help="Allow advanced-tier packages.")
    parser.add_argument("--confirm-advanced", action="store_true", help="Confirm advanced-tier changes.")
    parser.add_argument("--backup-dir", help="Custom backup snapshot directory.")
    parser.add_argument("--adb-path", help="Explicit path to adb binary.")
    args = parser.parse_args(argv)

    try:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8-sig"))
        if args.apply and plan.get("user_approved") is not True:
            raise ValueError(
                "Refusing --apply without explicit user approval ('user_approved': true). "
                "Ask the user what to change and what NOT to change first."
            )
        client = adb or c.AdbClient(args.adb_path)
        res = execute_plan(
            client,
            plan,
            dry_run=not args.apply,
            include_advanced=args.include_advanced,
            confirm_advanced=args.confirm_advanced,
            backup_dir=Path(args.backup_dir) if args.backup_dir else None,
        )
        print(json.dumps(res, indent=2))
        return 0
    except (c.AdbError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
