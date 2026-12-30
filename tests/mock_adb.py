"""Stateful mock ADB runner simulating 8 Indian smartphone brand fixtures."""

from __future__ import annotations

import hashlib
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _common import AdbDeviceEntry, CommandOutput  # noqa: E402


@dataclass
class MockDevice:
    serial: str
    state: str = "device"
    props: dict[str, str] = field(default_factory=dict)
    installed: set[str] = field(default_factory=set)
    disabled: set[str] = field(default_factory=set)
    third_party_installers: dict[str, str] = field(default_factory=dict)
    launchers: list[str] = field(default_factory=list)
    files: dict[str, bytes] = field(default_factory=dict)
    settings_global: dict[str, str] = field(
        default_factory=lambda: {"private_dns_mode": "opportunistic", "private_dns_specifier": ""}
    )
    permissions: dict[str, set[str]] = field(default_factory=dict)
    battery_level: int = 78
    data_free_kb: int = 42_000_000
    legacy_android: bool = False
    block_system_uninstall: bool = False
    appops_overlay: dict[str, str] = field(default_factory=dict)


class MockAdbRunner:
    def __init__(self, devices: list[MockDevice] | None = None) -> None:
        self.devices: dict[str, MockDevice] = {d.serial: d for d in (devices or [])}

    def list_devices(self) -> list[AdbDeviceEntry]:
        return [AdbDeviceEntry(d.serial, d.state) for d in self.devices.values()]

    def shell(self, serial: str, command: str, timeout: int = 30) -> CommandOutput:
        dev = self.devices.get(serial)
        if not dev:
            return CommandOutput(1, "", f"device '{serial}' not found")

        if command == "getprop":
            return CommandOutput(0, "\n".join(f"[{k}]: [{v}]" for k, v in dev.props.items()), "")

        if command == "dumpsys battery":
            return CommandOutput(0, f"Current Battery Service state:\n  level: {dev.battery_level}\n", "")

        if command == "dumpsys batterystats --charged":
            return CommandOutput(
                0,
                "Estimated power use (mAh):\n"
                "  Capacity: 5000, Computed drain: 1200, actual drain: 1100-1200\n"
                "  UID u0a231: 142.5 ( cpu=80 wake=12 )\n"
                "  u0a104: 48.2 ( cpu=30 )\n"
                "\n"
                "Other section:\n",
                "",
            )

        if command.startswith("pm trim-caches "):
            return CommandOutput(0, "", "")

        if command in ("df -k /data", "df /data"):
            header = "Filesystem     1K-blocks     Used Available Use% Mounted on"
            if dev.legacy_android:
                row = "/dev/block/mmcblk0p29 24G 11.5G 12.5G 48% /data"
            else:
                row = f"/dev/block/dm-1 110000000 68000000 {dev.data_free_kb}  62% /data"
            return CommandOutput(0, f"{header}\n{row}", "")

        if command.startswith("pm list packages"):
            tokens = command.split()
            if "-i" in tokens and "-3" in tokens:
                return CommandOutput(
                    0,
                    "\n".join(f"package:{p} installer={inst}" for p, inst in sorted(dev.third_party_installers.items())),
                    "",
                )
            if "-d" in tokens:
                return CommandOutput(0, "\n".join(f"package:{p}" for p in sorted(dev.disabled)), "")
            if "-s" in tokens:
                sys_pkgs = sorted(dev.installed - set(dev.third_party_installers.keys()))
                return CommandOutput(0, "\n".join(f"package:{p}" for p in sys_pkgs), "")
            return CommandOutput(0, "\n".join(f"package:{p}" for p in sorted(dev.installed)), "")

        if "query-activities" in command and "HOME" in command:
            if dev.legacy_android:
                return CommandOutput(127, "", "cmd: not found")
            return CommandOutput(0, "\n".join(f"{pkg}/.HomeActivity" for pkg in dev.launchers), "")

        if "resolve-activity" in command and "HOME" in command:
            if command.startswith("cmd ") and dev.legacy_android:
                return CommandOutput(127, "", "cmd: not found")
            return CommandOutput(0, "\n".join(f"{pkg}/.HomeActivity" for pkg in dev.launchers), "")

        if command.startswith("appops get "):
            parts = shlex.split(command)
            pkg, op = parts[2], parts[3]
            mode = dev.appops_overlay.get(pkg, "default")
            return CommandOutput(0, f"{op}: {mode}", "")

        if command.startswith("pm uninstall"):
            pkg = shlex.split(command)[-1]
            if dev.block_system_uninstall and pkg in dev.installed and pkg not in dev.third_party_installers:
                return CommandOutput(1, "Failure [only root can delete system app for a particular user]", "")
            if pkg in dev.installed:
                dev.installed.remove(pkg)
                dev.disabled.discard(pkg)
                return CommandOutput(0, "Success", "")
            return CommandOutput(1, "Failure [not installed for 0]", "")

        if command.startswith("pm disable-user"):
            pkg = shlex.split(command)[-1]
            if pkg in dev.installed:
                dev.disabled.add(pkg)
                return CommandOutput(0, f"Package {pkg} new state: disabled-user", "")
            return CommandOutput(1, "", f"Unknown package: {pkg}")

        if command.startswith("pm enable "):
            pkg = shlex.split(command)[-1]
            if pkg in dev.installed:
                dev.disabled.discard(pkg)
                return CommandOutput(0, f"Package {pkg} new state: enabled", "")
            return CommandOutput(1, "", f"Unknown package: {pkg}")

        if command.startswith("cmd package install-existing "):
            if dev.legacy_android:
                return CommandOutput(127, "", "cmd: not found")
            pkg = shlex.split(command)[-1]
            dev.installed.add(pkg)
            return CommandOutput(0, f"Package {pkg} installed for user: 0", "")

        if command.startswith("pm install-existing "):
            pkg = shlex.split(command)[-1]
            dev.installed.add(pkg)
            return CommandOutput(0, f"Package {pkg} installed for user: 0", "")

        if command.startswith("settings get global "):
            key = command.split()[-1]
            return CommandOutput(0, dev.settings_global.get(key, "null"), "")

        if command.startswith("settings put global "):
            parts = shlex.split(command)
            dev.settings_global[parts[3]] = parts[4]
            return CommandOutput(0, "", "")

        if command.startswith("dumpsys package "):
            pkg = shlex.split(command)[-1]
            perms = sorted(dev.permissions.get(pkg, set()))
            lines = ["runtime permissions:"] + [f"      {p}: granted=true" for p in perms]
            return CommandOutput(0, "\n".join(lines), "")

        if command.startswith("pm revoke "):
            parts = shlex.split(command)
            dev.permissions.get(parts[2], set()).discard(parts[3])
            return CommandOutput(0, "", "")

        if command.startswith("pm grant "):
            parts = shlex.split(command)
            dev.permissions.setdefault(parts[2], set()).add(parts[3])
            return CommandOutput(0, "", "")

        if command.startswith("if [ -d ") and "find " in command:
            target = shlex.split(command)[3]
            prefix = target.rstrip("/") + "/"
            if dev.legacy_android and "stat -c" in command:
                return CommandOutput(127, "", "stat: not found")
            if "ls -ln" in command:
                lines = [
                    f"-rw-rw---- 1 1023 1023 {len(data)} 2026-12-01 10:20 {path}"
                    for path, data in sorted(dev.files.items())
                    if path.startswith(prefix)
                ]
                return CommandOutput(0, "\n".join(lines), "")
            lines = [f"{len(data)}\t{path}" for path, data in sorted(dev.files.items()) if path.startswith(prefix)]
            return CommandOutput(0, "\n".join(lines), "")

        if command.startswith("sha256sum "):
            target = shlex.split(command)[1]
            if target in dev.files:
                return CommandOutput(0, f"{hashlib.sha256(dev.files[target]).hexdigest()}  {target}", "")
            return CommandOutput(1, "", "No such file")

        if command.startswith("rm -rf -- "):
            target = shlex.split(command)[3]
            for key in list(dev.files.keys()):
                if key == target or key.startswith(target.rstrip("/") + "/"):
                    del dev.files[key]
            return CommandOutput(0, "", "")

        return CommandOutput(1, "", f"Unsupported mock command: {command}")


def make_redmi_note_13_in(serial: str = "REDMI123") -> MockDevice:
    dup = b"IDENTICAL_IMAGE_CONTENT_" * 1000
    return MockDevice(
        serial=serial,
        props={
            "ro.product.manufacturer": "Xiaomi",
            "ro.product.brand": "Redmi",
            "ro.product.model": "2312DRAABC",
            "ro.product.device": "garnet",
            "ro.build.version.release": "14",
            "ro.build.version.sdk": "34",
            "ro.mi.os.version.name": "OS1.0.5.0.UNRINXM",
            "ro.boot.hwc": "IN",
        },
        installed={
            "android",
            "com.android.systemui",
            "com.miui.home",
            "com.miui.securitycenter",
            "com.miui.msa.global",
            "com.miui.analytics",
            "com.miui.hybrid",
            "com.xiaomi.mipicks",
            "com.glance.internet",
            "com.xiaomi.joyose",
            "com.facebook.appmanager",
            "com.google.android.apps.podcasts",
            "com.google.android.apps.nbu.paisa.user",
            "com.digilocker.android",
        },
        launchers=["com.miui.home"],
        third_party_installers={
            "com.google.android.apps.nbu.paisa.user": "com.android.vending",
            "com.digilocker.android": "com.android.vending",
            "com.sketchy.loanapp": "com.android.packageinstaller",
            "com.vendor.helper": "com.xiaomi.mipicks",
        },
        permissions={
            "com.sketchy.loanapp": {"android.permission.READ_SMS"},
            "com.google.android.apps.nbu.paisa.user": {"android.permission.READ_SMS"},
        },
        appops_overlay={
            "com.sketchy.loanapp": "allow; time=+5m",
        },
        files={
            "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/.Statuses/s1.jpg": b"s" * 20480,
            "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images/Sent/IMG-1.jpg": b"i" * 51200,
            "/sdcard/Android/media/com.whatsapp/WhatsApp/.Shared/tmp.bin": b"t" * 4096,
            "/sdcard/Android/media/com.whatsapp/WhatsApp/Databases/msgstore.db.crypt14": b"DB" * 10000,
            "/sdcard/Android/data/org.telegram.messenger/files/Telegram/Telegram Video/v.mp4": b"v" * 102400,
            "/sdcard/Download/old-installer.apk": b"a" * 300000,
            "/sdcard/Download/copy_1.jpg": dup,
            "/sdcard/Pictures/copy_2.jpg": dup,
            "/sdcard/DCIM/.thumbnails/th1.jpg": b"z" * 8192,
        },
    )


def make_android17_device(serial: str = "A17PHONE", sdk: str = "37", release: str = "17") -> MockDevice:
    return MockDevice(
        serial=serial,
        block_system_uninstall=True,
        props={
            "ro.product.manufacturer": "Google",
            "ro.product.brand": "google",
            "ro.product.model": "Pixel 10",
            "ro.build.version.release": release,
            "ro.build.version.sdk": sdk,
            "ro.product.locale": "en-IN",
        },
        installed={
            "com.google.android.apps.nexuslauncher",
            "com.google.android.apps.tips",
            "com.facebook.appmanager",
            "com.sketchy.lanapp",
        },
        launchers=["com.google.android.apps.nexuslauncher"],
        third_party_installers={
            "com.facebook.appmanager": "com.android.vending",
            "com.sketchy.lanapp": "com.android.packageinstaller",
        },
        permissions={
            "com.sketchy.lanapp": {"android.permission.ACCESS_LOCAL_NETWORK"},
        },
    )


def make_old_android7_redmi(serial: str = "OLDREDMI7") -> MockDevice:
    return MockDevice(
        serial=serial,
        legacy_android=True,
        props={
            "ro.product.manufacturer": "Xiaomi",
            "ro.product.brand": "Redmi",
            "ro.product.model": "Redmi Note 4",
            "ro.build.version.release": "7.0",
            "ro.build.version.sdk": "24",
            "ro.miui.ui.version.name": "V11",
            "ro.boot.hwc": "IN",
        },
        installed={"com.miui.home", "com.miui.msa.global", "com.miui.analytics"},
        launchers=["com.miui.home"],
        files={
            "/sdcard/Download/old phone app.apk": b"a" * 20480,
        },
    )


def make_indian_brand_fleet() -> list[MockDevice]:
    return [
        make_redmi_note_13_in(),
        MockDevice(
            serial="SAM001",
            props={
                "ro.product.manufacturer": "samsung",
                "ro.product.brand": "samsung",
                "ro.product.model": "SM-M346B",
                "ro.build.version.release": "14",
                "ro.build.version.oneui": "60100",
                "ro.csc.country_code": "INDIA",
            },
            installed={"com.aura.oobe.samsung.gl", "com.mygalaxy", "com.samsung.android.app.spage"},
            launchers=["com.sec.android.app.launcher"],
        ),
        MockDevice(
            serial="RLM001",
            props={
                "ro.product.manufacturer": "realme",
                "ro.product.brand": "realme",
                "ro.product.model": "RMX3782",
                "ro.build.version.release": "14",
                "ro.build.version.oplusrom": "V14.0.0",
                "ro.product.locale": "en-IN",
            },
            installed={"com.heytap.market", "com.opos.cs", "com.finshell.fin"},
            launchers=["com.android.launcher"],
        ),
        MockDevice(
            serial="ONE001",
            props={
                "ro.product.manufacturer": "OnePlus",
                "ro.product.brand": "OnePlus",
                "ro.product.model": "CPH2585",
                "ro.build.version.release": "14",
                "ro.build.version.oplusrom": "V14.0.0",
                "ro.boot.hwc": "IN",
            },
            installed={"com.heytap.market", "com.oplus.statistics.rom", "com.oneplus.brickmode"},
            launchers=["com.android.launcher"],
        ),
        MockDevice(
            serial="VIV001",
            props={
                "ro.product.manufacturer": "vivo",
                "ro.product.brand": "iQOO",
                "ro.product.model": "I2218",
                "ro.build.version.release": "14",
                "ro.vivo.os.version": "14.0",
                "ro.boot.country_code": "IN",
            },
            installed={"com.vivo.appstore", "com.vivo.browser", "com.vivo.feedback"},
            launchers=["com.bbk.launcher2"],
        ),
        MockDevice(
            serial="TEC001",
            props={
                "ro.product.manufacturer": "TECNO",
                "ro.product.brand": "TECNO",
                "ro.product.model": "TECNO CL6",
                "ro.build.version.release": "14",
                "ro.tranos.version": "14.0",
                "ro.product.locale.region": "IN",
            },
            installed={"com.transsion.palmplay", "com.transsion.ahagames", "com.transsion.phonemaster"},
            launchers=["com.transsion.hilauncher"],
        ),
        MockDevice(
            serial="MOTO001",
            props={
                "ro.product.manufacturer": "motorola",
                "ro.product.brand": "motorola",
                "ro.product.model": "moto edge 50",
                "ro.build.version.release": "14",
                "ro.product.locale": "en-IN",
            },
            installed={"com.glance.lockscreenM", "com.taboola.mip", "com.motorola.brapps"},
            launchers=["com.motorola.launcher3"],
        ),
        MockDevice(
            serial="NTH001",
            props={
                "ro.product.manufacturer": "Nothing",
                "ro.product.brand": "Nothing",
                "ro.product.model": "A142",
                "ro.build.version.release": "14",
                "ro.build.display.id": "Pacman-U2.6-IND",
            },
            installed={"com.facebook.services", "com.nothing.wallpaper.ai"},
            launchers=["com.nothing.launcher"],
        ),
    ]
