#!/usr/bin/env python3
"""Configure Private DNS ad-blocking or revoke a single risky app permission (dry-run default)."""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def main(argv: list[str] | None = None, adb: c.AdbRunner | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage Private DNS or revoke a single runtime permission.")
    parser.add_argument("--serial", help="Target device serial.")
    parser.add_argument("--set-dns", choices=tuple(c.DNS_PRESETS.keys()), help="Private DNS preset.")
    parser.add_argument("--custom-dns", help="Custom Private DNS hostname (e.g., abc.dns.nextdns.io).")
    parser.add_argument("--revoke", help="Revoke permission in PACKAGE:PERMISSION format.")
    parser.add_argument("--apply", action="store_true", help="Apply change (default is dry-run).")
    parser.add_argument("--backup-dir", help="Custom backup snapshot directory.")
    parser.add_argument("--adb-path", help="Explicit path to adb binary.")
    args = parser.parse_args(argv)
    backup_dir = Path(args.backup_dir) if args.backup_dir else None

    try:
        client = adb or c.AdbClient(args.adb_path)
        device = c.detect_device_dict(client, args.serial)
        serial = device["serial"]

        if args.set_dns or args.custom_dns:
            sdk_ver = int(device.get("sdk_version") or 0)
            if 0 < sdk_ver < 28:
                print(
                    json.dumps(
                        {
                            "status": "unsupported",
                            "reason": f"Private DNS requires Android 9 (API 28)+; device is SDK {sdk_ver}.",
                        }
                    ),
                    file=sys.stderr,
                )
                return 1
            if args.custom_dns:
                host = args.custom_dns.strip().lower()
                if not c.is_valid_hostname(host):
                    print(json.dumps({"status": "blocked", "reason": f"Invalid hostname: {args.custom_dns!r}"}), file=sys.stderr)
                    return 2
                mode, spec = "hostname", host
            else:
                mode, spec = c.DNS_PRESETS[args.set_dns]

            if not args.apply:
                print(json.dumps({"status": "dry_run", "mode": mode, "specifier": spec}, indent=2))
                return 0
            prev = c.get_private_dns(client, serial)
            snap = c.save_snapshot(device, [], backup_dir=backup_dir, previous_dns=prev)
            out1 = client.shell(serial, f"settings put global private_dns_mode {shlex.quote(mode)}", timeout=10)
            ok = out1.ok
            if ok and mode == "hostname" and spec:
                out2 = client.shell(serial, f"settings put global private_dns_specifier {shlex.quote(spec)}", timeout=10)
                ok = out2.ok
            print(json.dumps({"status": "ok" if ok else "error", "mode": mode, "specifier": spec, "snapshot_path": str(snap)}, indent=2))
            return 0 if ok else 1

        if args.revoke:
            pkg, sep, perm = args.revoke.partition(":")
            if not sep or not c.is_valid_package_id(pkg) or not c.is_valid_permission(perm):
                print(json.dumps({"status": "blocked", "reason": "Use PACKAGE:android.permission.NAME"}), file=sys.stderr)
                return 2
            if prot := c.get_protected_reason(pkg):
                print(
                    json.dumps({"status": "blocked", "reason": f"Protected package permission refused: {prot}"}),
                    file=sys.stderr,
                )
                return 2
            if not args.apply:
                print(json.dumps({"status": "dry_run", "package": pkg, "permission": perm}, indent=2))
                return 0
            snap = c.save_snapshot(
                device,
                [],
                backup_dir=backup_dir,
                revoked_permissions=[{"package": pkg, "permission": perm}],
            )
            out = client.shell(serial, f"pm revoke {shlex.quote(pkg)} {shlex.quote(perm)}", timeout=15)
            print(json.dumps({"status": "ok" if out.ok else "error", "package": pkg, "permission": perm, "snapshot_path": str(snap)}, indent=2))
            return 0 if out.ok else 1

        print(json.dumps({"private_dns": c.get_private_dns(client, serial)}, indent=2))
        return 0
    except c.AdbError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
