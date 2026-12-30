#!/usr/bin/env python3
"""List backup snapshots or restore packages, Private DNS, and permissions (dry-run default)."""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def list_snapshots(backup_dir: Path | None = None) -> list[dict[str, Any]]:
    target = backup_dir or c.DEFAULT_BACKUP_DIR
    if not target.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in sorted(target.glob("*.snapshot.json"), reverse=True):
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
            out.append(
                {
                    "path": str(path),
                    "created_at": raw.get("created_at", ""),
                    "device": raw.get("device", {}),
                    "packages_count": len(raw.get("packages", [])),
                    "has_dns_backup": bool(raw.get("previous_dns")),
                    "revoked_permissions_count": len(raw.get("revoked_permissions", [])),
                }
            )
        except (OSError, ValueError):
            continue
    return out


def restore_from_snapshot(
    adb: c.AdbRunner,
    snapshot_path: Path,
    serial: str | None = None,
    dry_run: bool = True,
    packages: set[str] | None = None,
) -> dict[str, Any]:
    raw = json.loads(snapshot_path.read_text(encoding="utf-8-sig"))
    target_serial = c.resolve_serial(adb, serial or raw.get("device", {}).get("serial"))
    results: dict[str, Any] = {
        "snapshot": str(snapshot_path),
        "serial": target_serial,
        "dry_run": dry_run,
        "packages": [],
        "private_dns": None,
        "permissions": [],
    }

    for item in raw.get("packages", []):
        pkg = item["id"]
        if packages is not None and pkg not in packages:
            continue
        action = item.get("action", "uninstall")
        cmd = (
            f"cmd package install-existing {shlex.quote(pkg)}"
            if action == "uninstall"
            else f"pm enable {shlex.quote(pkg)}"
        )
        if dry_run:
            results["packages"].append({"id": pkg, "action": "restore", "command": cmd, "status": "dry_run"})
        else:
            out = adb.shell(target_serial, cmd, timeout=30)
            low = out.stdout.lower()
            ok = out.ok and "exception" not in low and "error:" not in low
            if not ok and action == "uninstall":
                # Fallback for Android 6-7 builds without `cmd package`
                out = adb.shell(target_serial, f"pm install-existing {shlex.quote(pkg)}", timeout=30)
                low = out.stdout.lower()
                ok = out.ok and "exception" not in low and "error:" not in low
            results["packages"].append({"id": pkg, "action": "restore", "status": "ok" if ok else "error", "output": (out.stdout or out.stderr).strip()})

    if packages is None and (prev_dns := raw.get("previous_dns")):
        mode = prev_dns.get("mode", "opportunistic")
        spec = prev_dns.get("specifier", "")
        if dry_run:
            results["private_dns"] = {"mode": mode, "specifier": spec, "status": "dry_run"}
        else:
            out = adb.shell(target_serial, f"settings put global private_dns_mode {shlex.quote(mode)}", timeout=10)
            ok = out.ok
            if ok and mode == "hostname" and spec:
                out2 = adb.shell(target_serial, f"settings put global private_dns_specifier {shlex.quote(spec)}", timeout=10)
                ok = out2.ok
            results["private_dns"] = {"mode": mode, "specifier": spec, "status": "ok" if ok else "error"}

    if packages is None:
        for rp in raw.get("revoked_permissions", []):
            pkg, perm = rp["package"], rp["permission"]
            if dry_run:
                results["permissions"].append({"package": pkg, "permission": perm, "status": "dry_run"})
            else:
                out = adb.shell(target_serial, f"pm grant {shlex.quote(pkg)} {shlex.quote(perm)}", timeout=15)
                results["permissions"].append({"package": pkg, "permission": perm, "status": "ok" if out.ok else "error"})

    return results


def main(argv: list[str] | None = None, adb: c.AdbRunner | None = None) -> int:
    parser = argparse.ArgumentParser(description="List or restore Phone Cleaner India backup snapshots.")
    parser.add_argument("--list", action="store_true", help="List saved snapshots.")
    parser.add_argument("--snapshot", help="Path to snapshot JSON file.")
    parser.add_argument("--packages", help="Optional comma-separated package IDs to restore selectively.")
    parser.add_argument("--backup-dir", help="Custom backup directory.")
    parser.add_argument("--serial", help="Override target device serial.")
    parser.add_argument("--apply", action="store_true", help="Execute restore (default is dry-run).")
    parser.add_argument("--adb-path", help="Explicit path to adb binary.")
    args = parser.parse_args(argv)

    if args.list or not args.snapshot:
        snaps = list_snapshots(Path(args.backup_dir) if args.backup_dir else None)
        print(json.dumps({"snapshots": snaps}, indent=2))
        return 0

    selected = {p.strip() for p in args.packages.split(",") if p.strip()} if args.packages else None
    try:
        client = adb or c.AdbClient(args.adb_path)
        res = restore_from_snapshot(
            client,
            Path(args.snapshot),
            serial=args.serial,
            dry_run=not args.apply,
            packages=selected,
        )
        print(json.dumps(res, indent=2))
        return 0
    except (c.AdbError, OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
