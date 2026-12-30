#!/usr/bin/env python3
"""Check ADB/environment readiness and detect connected Android phone(s) as JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def run_doctor(adb_path: str | None = None) -> dict:
    profiles = c.load_profiles()
    pkg_count = sum(len(p.get("packages", [])) for p in profiles)
    exact_prot, pref_prot = c.load_protected_rules()
    report: dict = {
        "python": sys.version.split()[0],
        "profiles_count": len(profiles),
        "curated_packages_count": pkg_count,
        "protected_exact_count": len(exact_prot),
        "protected_prefixes_count": len(pref_prot),
        "adb_path": None,
        "adb_error": None,
        "install_hints": None,
        "devices": [],
    }
    try:
        client = c.AdbClient(adb_path)
        report["adb_path"] = client.adb_path
        report["devices"] = [
            {"serial": d.serial, "state": d.state, "details": d.details}
            for d in client.list_devices()
        ]
    except c.AdbNotFoundError as exc:
        report["adb_error"] = str(exc)
        report["install_hints"] = {
            "windows": "winget install Google.PlatformTools",
            "macos": "brew install android-platform-tools",
            "linux": "sudo apt install adb",
            "official_zip": "https://developer.android.com/tools/releases/platform-tools",
        }
    except c.AdbError as exc:
        report["adb_error"] = str(exc)
    return report


def main(argv: list[str] | None = None, adb: c.AdbRunner | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check environment and detect connected Android device.")
    parser.add_argument("--doctor", action="store_true", help="Report Python, ADB, profiles, and raw devices.")
    parser.add_argument("--serial", help="Target specific device serial.")
    parser.add_argument("--adb-path", help="Explicit path to adb binary.")
    args = parser.parse_args(argv)

    if args.doctor:
        print(json.dumps(run_doctor(args.adb_path), indent=2))
        return 0

    try:
        client = adb or c.AdbClient(args.adb_path)
        info = c.detect_device_dict(client, args.serial)
        print(json.dumps(info, indent=2))
        return 0
    except c.AdbError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
