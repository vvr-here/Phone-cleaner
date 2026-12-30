"""Shared stdlib-only ADB wrapper, profile loader, and hard safety guards."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

REPO_ROOT = Path(__file__).resolve().parent.parent
PROFILES_DIR = REPO_ROOT / "profiles"
PROTECTED_FILE = PROFILES_DIR / "protected-packages.json"
DEFAULT_BACKUP_DIR = Path.home() / ".phone-cleaner-india" / "backups"

_INDIA_MARKERS = {"IN", "INS", "INU", "IND", "INDIA"}
_ALLOWED_STORAGE_PREFIXES = ("/sdcard/", "/storage/emulated/0/")
_SHELL_META_RE = re.compile(r"[;&|`$<>()\n\r]")
_PKG_RE = re.compile(r"^[a-zA-Z0-9_]+(\.[a-zA-Z0-9_]+)+$")
_PERM_RE = re.compile(r"^android\.permission\.[A-Z0-9_]+$")
_HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$"
)

# Floor safety net even if protected-packages.json were tampered with or missing.
_FLOOR_PROTECTED = {
    "android": "Core Android OS framework",
    "com.android.systemui": "Status bar, notifications, and navigation UI",
    "com.android.settings": "Android Settings app",
    "com.android.phone": "Cellular calling and SIM stack",
    "com.google.android.gms": "Google Play Services",
    "com.android.vending": "Google Play Store",
    "com.miui.securitycenter": "MIUI/HyperOS Security Center (bootloop risk)",
    "com.xiaomi.finddevice": "Xiaomi Find Device (bootloop risk)",
}

DNS_PRESETS: dict[str, tuple[str, str]] = {
    "adguard": ("hostname", "dns.adguard-dns.com"),
    "quad9": ("hostname", "dns.quad9.net"),
    "cloudflare": ("hostname", "security.cloudflare-dns.com"),
    "off": ("opportunistic", ""),
}


class AdbError(RuntimeError):
    """Base ADB execution error."""


class AdbNotFoundError(AdbError):
    """ADB executable not found."""


class NoDeviceError(AdbError):
    """No connected Android device."""


class DeviceNotAuthorizedError(AdbError):
    """USB debugging prompt has not been accepted on the phone."""


@dataclass(slots=True)
class CommandOutput:
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


@dataclass(slots=True)
class AdbDeviceEntry:
    serial: str
    state: str
    details: str = ""


class AdbRunner(Protocol):
    def list_devices(self) -> list[AdbDeviceEntry]: ...
    def shell(self, serial: str, command: str, timeout: int = 30) -> CommandOutput: ...


def find_adb_binary(explicit_path: str | None = None) -> str:
    if explicit_path:
        if Path(explicit_path).is_file():
            return explicit_path
        raise AdbNotFoundError(f"Configured ADB path does not exist: {explicit_path}")

    found = shutil.which("adb")
    if found:
        return found

    exe = "adb.exe" if os.name == "nt" else "adb"
    candidates: list[Path] = [
        Path.cwd() / "tools" / "platform-tools" / exe,
        REPO_ROOT / "tools" / "platform-tools" / exe,
    ]
    for env_key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        val = os.environ.get(env_key)
        if val:
            candidates.append(Path(val) / "platform-tools" / exe)
    if os.name == "nt" and (local := os.environ.get("LOCALAPPDATA")):
        candidates.append(Path(local) / "Android" / "Sdk" / "platform-tools" / exe)
        candidates.append(Path(local) / "Microsoft" / "WinGet" / "Links" / exe)
        winget_pkgs = Path(local) / "Microsoft" / "WinGet" / "Packages"
        if winget_pkgs.is_dir():
            for pkg_dir in sorted(winget_pkgs.glob("Google.PlatformTools*")):
                candidates.append(pkg_dir / "platform-tools" / exe)

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    raise AdbNotFoundError(
        "ADB (Android Platform Tools) not found. Install via: "
        "Windows `winget install Google.PlatformTools` | "
        "macOS `brew install android-platform-tools` | "
        "Linux `sudo apt install adb`."
    )


class AdbClient:
    """Safe subprocess ADB wrapper (shell=False, explicit timeouts)."""

    def __init__(self, adb_path: str | None = None) -> None:
        self.adb_path = find_adb_binary(adb_path)

    def _run(self, args: list[str], timeout: int = 30) -> CommandOutput:
        try:
            proc = subprocess.run(
                [self.adb_path, *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
                shell=False,
            )
            return CommandOutput(proc.returncode, proc.stdout, proc.stderr)
        except subprocess.TimeoutExpired as exc:
            raise AdbError(f"ADB timed out after {timeout}s: {' '.join(args)}") from exc
        except OSError as exc:
            raise AdbError(f"Failed to run ADB: {exc}") from exc

    def list_devices(self) -> list[AdbDeviceEntry]:
        out = self._run(["devices", "-l"], timeout=15)
        if not out.ok:
            raise AdbError(out.stderr.strip() or "Failed to run adb devices.")
        entries: list[AdbDeviceEntry] = []
        for line in out.stdout.splitlines():
            line = line.strip()
            if not line or line.startswith("List of devices") or line.startswith("*"):
                continue
            parts = line.split(None, 2)
            if len(parts) >= 2:
                entries.append(AdbDeviceEntry(parts[0], parts[1], parts[2] if len(parts) > 2 else ""))
        return entries

    def shell(self, serial: str, command: str, timeout: int = 30) -> CommandOutput:
        return self._run(["-s", serial, "shell", command], timeout=timeout)


def resolve_serial(adb: AdbRunner, serial: str | None = None) -> str:
    devices = adb.list_devices()
    if not devices:
        raise NoDeviceError(
            "No Android device detected. Plug in a data USB cable and enable USB Debugging "
            "(see skills/clean-phone/references/USB_DEBUGGING_SETUP.md)."
        )
    if serial:
        match = next((d for d in devices if d.serial == serial), None)
        if not match:
            avail = ", ".join(d.serial for d in devices)
            raise NoDeviceError(f"Device '{serial}' not found. Connected: {avail}")
        if match.state == "unauthorized":
            raise DeviceNotAuthorizedError(
                f"Device '{serial}' is unauthorized. Unlock the phone and tap 'Allow USB debugging'."
            )
        if match.state != "device":
            raise AdbError(f"Device '{serial}' is in state '{match.state}' (expected 'device').")
        return serial

    ready = [d for d in devices if d.state == "device"]
    if ready:
        return ready[0].serial
    unauth = [d for d in devices if d.state == "unauthorized"]
    if unauth:
        raise DeviceNotAuthorizedError(
            f"Device '{unauth[0].serial}' is unauthorized. Unlock the phone and tap 'Allow USB debugging'."
        )
    raise AdbError(f"Connected device '{devices[0].serial}' is in state '{devices[0].state}'.")


def load_protected_rules(protected_path: Path | None = None) -> tuple[dict[str, str], dict[str, str]]:
    path = protected_path or PROTECTED_FILE
    exact = dict(_FLOOR_PROTECTED)
    prefixes: dict[str, str] = {}
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        exact.update(data.get("packages", {}))
        prefixes.update(data.get("prefixes", {}))
    return exact, prefixes


def get_protected_reason(package_id: str, protected_path: Path | None = None) -> str:
    exact, prefixes = load_protected_rules(protected_path)
    if package_id in exact:
        return exact[package_id]
    for prefix, reason in prefixes.items():
        if package_id.startswith(prefix):
            return reason
    return ""


def is_valid_package_id(package_id: str) -> bool:
    return bool(_PKG_RE.match(package_id))


def is_valid_permission(permission: str) -> bool:
    return bool(_PERM_RE.match(permission))


def is_valid_hostname(host: str) -> bool:
    return bool(_HOSTNAME_RE.match(host))


def validate_storage_path(path: str) -> str:
    if not path or "\x00" in path:
        raise ValueError(f"Invalid empty or null path: {path!r}")
    if _SHELL_META_RE.search(path):
        raise ValueError(f"Refusing path with shell metacharacters: {path!r}")
    normalized = path.replace("\\", "/")
    if "/../" in f"{normalized}/" or normalized.endswith("/..") or normalized.startswith("../"):
        raise ValueError(f"Refusing path traversal: {path!r}")
    if not any(normalized.startswith(p) for p in _ALLOWED_STORAGE_PREFIXES):
        raise ValueError(f"Refusing path outside /sdcard/ or /storage/emulated/0/: {path!r}")
    if normalized.rstrip("/") in ("/sdcard", "/storage/emulated/0"):
        raise ValueError("Refusing to target internal storage root.")
    return normalized


_PROTECTED_STORAGE_ROOTS = {
    "/sdcard/android",
    "/sdcard/android/data",
    "/sdcard/android/media",
    "/sdcard/android/media/com.whatsapp",
    "/sdcard/android/media/com.whatsapp/whatsapp",
    "/sdcard/android/media/com.whatsapp/whatsapp/media",
    "/sdcard/android/media/com.whatsapp.w4b",
    "/sdcard/android/media/com.whatsapp.w4b/whatsapp business",
    "/sdcard/android/media/com.whatsapp.w4b/whatsapp business/media",
    "/sdcard/whatsapp",
    "/sdcard/whatsapp/media",
    "/sdcard/whatsapp business",
    "/sdcard/whatsapp business/media",
    "/sdcard/telegram",
    "/sdcard/dcim",
    "/sdcard/dcim/camera",
    "/sdcard/pictures",
    "/sdcard/movies",
    "/sdcard/download",
    "/sdcard/documents",
    "/sdcard/music",
}


def is_protected_storage_path(path: str) -> bool:
    stripped = path.lower().replace("\\", "/").rstrip("/")
    canonical = stripped
    if canonical.startswith("/storage/emulated/0/"):
        canonical = "/sdcard/" + canonical[len("/storage/emulated/0/") :]
    elif canonical == "/storage/emulated/0":
        return True
    if canonical in _PROTECTED_STORAGE_ROOTS:
        return True
    with_slash = f"{canonical}/"
    return any(
        token in with_slash
        for token in (
            "/databases/",
            "/backups/",
            "msgstore",
        )
    )


def format_bytes(num_bytes: int) -> str:
    val = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024 or unit == "TB":
            return f"{int(val)} B" if unit == "B" else f"{val:.1f} {unit}"
        val /= 1024
    return f"{val:.1f} TB"


def get_props(adb: AdbRunner, serial: str) -> dict[str, str]:
    out = adb.shell(serial, "getprop", timeout=20)
    props: dict[str, str] = {}
    if not out.ok:
        return props
    pat = re.compile(r"^\[([^\]]+)\]: \[(.*)\]$")
    for line in out.stdout.splitlines():
        if m := pat.match(line.strip()):
            props[m.group(1)] = m.group(2)
    return props


def classify_brand_family(manufacturer: str, brand: str, model: str) -> str:
    text = " ".join((manufacturer, brand, model)).lower()
    if any(k in text for k in ("xiaomi", "redmi", "poco")):
        return "xiaomi"
    if "samsung" in text:
        return "samsung"
    if any(k in text for k in ("realme", "oppo", "oneplus", "oplus")):
        return "bbk_oplus"
    if any(k in text for k in ("vivo", "iqoo")):
        return "vivo"
    if any(k in text for k in ("tecno", "infinix", "itel", "transsion")):
        return "transsion"
    if any(k in text for k in ("motorola", "moto")):
        return "motorola"
    if any(k in text for k in ("nothing", "cmf")):
        return "nothing"
    if any(k in text for k in ("google", "pixel")):
        return "google"
    if any(k in text for k in ("lava", "micromax", "karbonn", "nokia", "hmd")):
        return "lava"
    return "generic"


def detect_skin(props: dict[str, str], brand_family: str) -> str:
    if v := props.get("ro.mi.os.version.name"):
        return f"HyperOS {v}"
    if v := props.get("ro.miui.ui.version.name"):
        return f"MIUI {v}"
    if v := props.get("ro.build.version.oneui"):
        return f"One UI {v}"
    if v := props.get("ro.build.version.oplusrom"):
        return f"ColorOS/OxygenOS {v}"
    if v := props.get("ro.build.version.opporom"):
        return f"ColorOS {v}"
    if v := props.get("ro.vivo.os.version"):
        return f"FuntouchOS {v}"
    if v := props.get("ro.tranos.version"):
        return f"HiOS/XOS {v}"
    return {
        "xiaomi": "MIUI / HyperOS",
        "samsung": "One UI",
        "bbk_oplus": "ColorOS / Realme UI / OxygenOS",
        "vivo": "FuntouchOS",
        "transsion": "HiOS / XOS",
        "motorola": "MyUX / Hello UI",
        "nothing": "Nothing OS",
        "google": "Pixel UI",
        "lava": "Stock Android",
    }.get(brand_family, "Android")


def detect_region(props: dict[str, str]) -> tuple[str, bool]:
    for key in (
        "ro.csc.country_code",
        "ro.csc.sales_code",
        "ro.boot.hwc",
        "ro.boot.country_code",
        "ro.vendor.oplus.regionmark",
        "persist.sys.oplus.region",
        "ro.oppo.regionmark",
        "ro.vendor.region",
        "ro.product.locale.region",
        "persist.sys.country",
    ):
        val = props.get(key, "").strip().upper()
        if val in _INDIA_MARKERS:
            return val, True
    locale = props.get("ro.product.locale", "").strip().upper()
    if locale.endswith(("-IN", "_IN")):
        return "IN", True
    for key in ("ro.build.display.id", "ro.build.flavor", "ro.product.name"):
        val = props.get(key, "").upper()
        if any(tok in val for tok in ("_IN", "INXM", "IND", "-IN")):
            return "IN", True
    return props.get("ro.csc.country_code", "").strip().upper(), False


def list_packages(adb: AdbRunner, serial: str, flags: str = "") -> set[str]:
    out = adb.shell(serial, f"pm list packages {flags}".strip(), timeout=30)
    pkgs: set[str] = set()
    if out.ok:
        for line in out.stdout.splitlines():
            line = line.strip()
            if line.startswith("package:"):
                pkg = line[8:].split()[0].strip()
                if pkg:
                    pkgs.add(pkg)
    return pkgs


def list_packages_with_installers(adb: AdbRunner, serial: str, third_party_only: bool = True) -> dict[str, str]:
    flag = "-i -3" if third_party_only else "-i"
    out = adb.shell(serial, f"pm list packages {flag}", timeout=30)
    result: dict[str, str] = {}
    if not out.ok:
        return result
    for line in out.stdout.splitlines():
        line = line.strip()
        if not line.startswith("package:"):
            continue
        if m := re.match(r"^package:(\S+)\s+installer=(\S+)$", line):
            result[m.group(1)] = m.group(2)
        else:
            result[line[8:].split()[0]] = "null"
    return result


def get_home_launchers(adb: AdbRunner, serial: str) -> set[str]:
    commands = (
        "cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.HOME",
        "cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME",
        "pm resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME",
    )
    for cmd in commands:
        out = adb.shell(serial, cmd, timeout=20)
        if not out.ok:
            continue
        launchers: set[str] = set()
        for line in out.stdout.splitlines():
            s = line.strip()
            if "/" in s and not s.startswith("Activity"):
                pkg = s.split("/", 1)[0].strip()
                # Exclude Settings FallbackHome stub so we never miscount real launchers
                if pkg and "." in pkg and pkg != "com.android.settings":
                    launchers.add(pkg)
        if launchers:
            return launchers
    return set()


def get_battery_percent(adb: AdbRunner, serial: str) -> int | None:
    out = adb.shell(serial, "dumpsys battery", timeout=10)
    if not out.ok:
        return None
    for line in out.stdout.splitlines():
        m = re.match(r"^\s*level:\s*(\d+)\s*$", line)
        if m:
            return int(m.group(1))
    return None


def _parse_size_token(token: str) -> int | None:
    t = token.strip().upper()
    if t.isdigit():
        return int(t) * 1024
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([KMGT])B?$", t)
    if not m:
        return None
    mult = {"K": 1024, "M": 1024**2, "G": 1024**3, "T": 1024**4}[m.group(2)]
    return int(float(m.group(1)) * mult)


def get_storage_free_bytes(adb: AdbRunner, serial: str) -> int | None:
    for cmd in ("df -k /data", "df /data"):
        out = adb.shell(serial, cmd, timeout=10)
        if not out.ok:
            continue
        for line in out.stdout.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 4:
                parsed = _parse_size_token(parts[3])
                if parsed is not None:
                    return parsed
    return None


def detect_device_dict(adb: AdbRunner, serial: str | None = None) -> dict[str, Any]:
    target = resolve_serial(adb, serial)
    props = get_props(adb, target)
    mfr = props.get("ro.product.manufacturer") or props.get("ro.product.vendor.manufacturer") or "unknown"
    brand = props.get("ro.product.brand") or props.get("ro.product.vendor.brand") or mfr
    model = props.get("ro.product.model") or props.get("ro.product.vendor.model") or "unknown"
    device_code = props.get("ro.product.device") or "unknown"
    android_ver = props.get("ro.build.version.release") or "unknown"
    try:
        sdk = int(props.get("ro.build.version.sdk") or 0)
    except ValueError:
        sdk = 0
    family = classify_brand_family(mfr, brand, model)
    skin = detect_skin(props, family)
    region_code, is_india = detect_region(props)
    free_bytes = get_storage_free_bytes(adb, target)
    return {
        "serial": target,
        "manufacturer": mfr,
        "brand": brand,
        "model": model,
        "device": device_code,
        "brand_family": family,
        "skin": skin,
        "android_version": android_ver,
        "sdk_version": sdk,
        "region_code": region_code,
        "is_india_variant": is_india,
        "connection_type": "wireless" if ":" in target else "usb",
        "battery_percent": get_battery_percent(adb, target),
        "storage_free_bytes": free_bytes,
        "storage_free_human": format_bytes(free_bytes) if free_bytes is not None else "unknown",
        "launchers": sorted(get_home_launchers(adb, target)),
    }


def load_profiles(profiles_dir: Path | None = None) -> list[dict[str, Any]]:
    target = profiles_dir or PROFILES_DIR
    profiles: list[dict[str, Any]] = []
    for path in sorted(target.glob("*.json")):
        if path.name == "protected-packages.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        profiles.append(data)
    return profiles


def match_profiles(device: dict[str, Any], profiles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    brand_l = str(device.get("brand", "")).lower()
    mfr_l = str(device.get("manufacturer", "")).lower()
    family = device.get("brand_family", "generic")
    matched: list[dict[str, Any]] = []
    for prof in profiles:
        pf = prof.get("brand_family", "")
        brands = [str(b).lower() for b in prof.get("brands", [])]
        if pf == "common" or pf == family or any(b in brand_l or b in mfr_l for b in brands if b != "all"):
            matched.append(prof)
        elif family == "nothing" and pf == "nothing":
            matched.append(prof)
        elif family in ("google", "lava") and "google" in brands:
            matched.append(prof)
    if family == "generic" and len(matched) <= 1:
        return profiles
    return matched


def get_private_dns(adb: AdbRunner, serial: str) -> dict[str, str]:
    mode_out = adb.shell(serial, "settings get global private_dns_mode", timeout=10)
    spec_out = adb.shell(serial, "settings get global private_dns_specifier", timeout=10)
    mode = mode_out.stdout.strip() if mode_out.ok else ""
    spec = spec_out.stdout.strip() if spec_out.ok else ""
    if mode in ("", "null"):
        mode = "opportunistic"
    if spec == "null":
        spec = ""
    return {"mode": mode, "specifier": spec}


def _safe_filename(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", text).strip("_") or "device"


def write_restore_artifacts(
    target_dir: Path,
    base: str,
    device: dict[str, Any],
    package_items: list[dict[str, Any]],
    previous_dns: dict[str, str] | None = None,
    revoked_permissions: list[dict[str, str]] | None = None,
    created_at: str | None = None,
) -> Path:
    snap_path = target_dir / f"{base}.snapshot.json"
    timestamp = created_at
    if timestamp is None and snap_path.is_file():
        try:
            timestamp = json.loads(snap_path.read_text(encoding="utf-8-sig")).get("created_at")
        except (OSError, ValueError):
            timestamp = None
    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()
    payload = {
        "version": 1,
        "created_at": timestamp,
        "device": device,
        "packages": package_items,
        "previous_dns": previous_dns,
        "revoked_permissions": revoked_permissions or [],
    }
    snap_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Standalone recovery scripts that work even without Python or AI!
    serial = device["serial"]
    bat = ["@echo off", "echo Restoring phone from Phone Cleaner India snapshot..."]
    sh = ["#!/usr/bin/env bash", "set -u", 'echo "Restoring phone from Phone Cleaner India snapshot..."']
    for item in package_items:
        pkg = item["id"]
        if item["action"] == "uninstall":
            bat.append(
                f"adb -s {serial} shell cmd package install-existing {pkg} || adb -s {serial} shell pm install-existing {pkg}"
            )
            sh.append(
                f"adb -s {shlex.quote(serial)} shell cmd package install-existing {shlex.quote(pkg)} "
                f"|| adb -s {shlex.quote(serial)} shell pm install-existing {shlex.quote(pkg)}"
            )
        else:
            bat.append(f"adb -s {serial} shell pm enable {pkg}")
            sh.append(f"adb -s {shlex.quote(serial)} shell pm enable {shlex.quote(pkg)}")
    if previous_dns:
        mode = previous_dns.get("mode", "opportunistic")
        spec = previous_dns.get("specifier", "")
        bat.append(f"adb -s {serial} shell settings put global private_dns_mode {mode}")
        sh.append(f"adb -s {shlex.quote(serial)} shell settings put global private_dns_mode {shlex.quote(mode)}")
        if mode == "hostname" and spec:
            bat.append(f"adb -s {serial} shell settings put global private_dns_specifier {spec}")
            sh.append(f"adb -s {shlex.quote(serial)} shell settings put global private_dns_specifier {shlex.quote(spec)}")
    for rp in revoked_permissions or []:
        bat.append(f"adb -s {serial} shell pm grant {rp['package']} {rp['permission']}")
        sh.append(f"adb -s {shlex.quote(serial)} shell pm grant {shlex.quote(rp['package'])} {shlex.quote(rp['permission'])}")
    bat.append("echo Done.")
    sh.append('echo "Done."')
    (target_dir / f"restore_{base}.bat").write_text("\r\n".join(bat) + "\r\n", encoding="utf-8")
    (target_dir / f"restore_{base}.sh").write_text("\n".join(sh) + "\n", encoding="utf-8")
    return snap_path


def save_snapshot(
    device: dict[str, Any],
    package_items: list[dict[str, Any]],
    backup_dir: Path | None = None,
    previous_dns: dict[str, str] | None = None,
    revoked_permissions: list[dict[str, str]] | None = None,
) -> Path:
    target_dir = backup_dir or DEFAULT_BACKUP_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d_%H%M%S")
    base = f"{_safe_filename(device['serial'])}_{stamp}"
    return write_restore_artifacts(
        target_dir,
        base,
        device,
        package_items,
        previous_dns=previous_dns,
        revoked_permissions=revoked_permissions,
        created_at=now.isoformat(),
    )
