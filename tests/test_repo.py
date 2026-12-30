"""Pure-stdlib end-to-end test suite for the AI-native Phone Cleaner India repo."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT))

import _common as c  # noqa: E402
import apply_plan  # noqa: E402
import detect_device  # noqa: E402
import privacy  # noqa: E402
import restore  # noqa: E402
import scan_phone  # noqa: E402
import validate_profiles  # noqa: E402
from tests.mock_adb import (  # noqa: E402
    MockAdbRunner,
    make_android17_device,
    make_indian_brand_fleet,
    make_old_android7_redmi,
    make_redmi_note_13_in,
)


class RepoStructureAndProfilesTest(unittest.TestCase):
    def test_no_desktop_app_or_package_bloat(self) -> None:
        for forbidden in ("src", "pyproject.toml", "run_gui.bat", "run_gui.sh"):
            self.assertFalse((REPO_ROOT / forbidden).exists(), f"Should not exist: {forbidden}")

    def test_universal_prompt_only_no_model_specific_files(self) -> None:
        for forbidden in (
            "CLAUDE.md",
            "GEMINI.md",
            "PROMPTS.md",
            ".claude",
            ".agents",
            ".cursor",
            ".github/copilot-instructions.md",
        ):
            self.assertFalse((REPO_ROOT / forbidden).exists(), f"Should not exist: {forbidden}")

        required = [
            "PROMPT.md",
            "AGENTS.md",
            "skills/clean-phone/SKILL.md",
            "skills/clean-phone/references/BRAND_QUIRKS_INDIA.md",
            "skills/clean-phone/references/STORAGE_CLEANUP.md",
            "skills/clean-phone/references/PRIVACY_HARDENING.md",
            "skills/clean-phone/references/USB_DEBUGGING_SETUP.md",
            "skills/clean-phone/references/RESALE_PREP.md",
            "skills/clean-phone/references/REGIONAL_GLOSSARY.md",
            "skills/clean-phone/references/SAFETY_AND_RECOVERY.md",
            "skills/clean-phone/references/RAW_ADB_FALLBACK.md",
            "examples/plan.example.json",
            "profiles/protected-packages.json",
        ]
        for rel in required:
            p = REPO_ROOT / rel
            self.assertTrue(p.is_file(), f"Missing required file: {rel}")

        skill_text = (REPO_ROOT / "skills/clean-phone/SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_text.startswith("---\n"), "SKILL.md missing YAML frontmatter")

        # Verify PROMPT.md contains a single copy-paste universal prompt fence
        prompt_text = (REPO_ROOT / "PROMPT.md").read_text(encoding="utf-8")
        self.assertEqual(prompt_text.count("```text"), 1, "PROMPT.md should contain exactly one universal prompt")
        for brand in ("claude", "chatgpt", "gemini", "codex", "cursor", "copilot", "antigravity"):
            self.assertNotIn(brand, prompt_text.lower(), f"PROMPT.md should be model-agnostic (found {brand!r})")

    def test_validate_profiles_and_markdown_links(self) -> None:
        self.assertEqual(validate_profiles.validate_profiles(), [])
        self.assertEqual(validate_profiles.validate_markdown_links(), [])

    def test_protected_denylist_blocks_india_critical_apps(self) -> None:
        for pkg in (
            "android",
            "com.android.systemui",
            "com.google.android.gms",
            "com.google.android.apps.nbu.paisa.user",
            "com.phonepe.app",
            "com.phonepe.app.business",
            "net.one97.paytm",
            "com.paytm.business",
            "com.mobikwik_new",
            "com.bharatpe.merchant",
            "in.org.npci.upiapp",
            "com.whatsapp",
            "com.whatsapp.w4b",
            "com.google.android.dialer",
            "com.google.android.apps.messaging",
            "com.digilocker.android",
            "in.gov.uidai.mAadhaarPlus",
            "com.miui.securitycenter",
            "com.xiaomi.finddevice",
            "com.transsion.phonemaster",
        ):
            self.assertTrue(c.get_protected_reason(pkg), f"Expected protected: {pkg}")


class DeviceAndScanTest(unittest.TestCase):
    def test_detects_all_8_indian_brand_fixtures(self) -> None:
        adb = MockAdbRunner(make_indian_brand_fleet())
        expected = [
            ("REDMI123", "xiaomi", True),
            ("SAM001", "samsung", True),
            ("RLM001", "bbk_oplus", True),
            ("ONE001", "bbk_oplus", True),
            ("VIV001", "vivo", True),
            ("TEC001", "transsion", True),
            ("MOTO001", "motorola", True),
            ("NTH001", "nothing", True),
        ]
        for serial, family, is_india in expected:
            info = c.detect_device_dict(adb, serial)
            self.assertEqual(info["brand_family"], family, serial)
            self.assertEqual(info["is_india_variant"], is_india, serial)
            self.assertEqual(info["battery_percent"], 78)
            self.assertGreater(info["storage_free_bytes"], 0)

    def test_full_scan_matches_bloat_storage_duplicates_and_privacy(self) -> None:
        dev = make_redmi_note_13_in()
        adb = MockAdbRunner([dev])
        report = scan_phone.scan_full(adb, dev.serial, find_duplicates=True)

        self.assertIn("xiaomi-india", report["matched_profiles"])
        self.assertIn("common-india-bloat", report["matched_profiles"])
        bloat_ids = {b["id"] for b in report["bloatware"]}
        self.assertIn("com.miui.msa.global", bloat_ids)
        self.assertIn("com.miui.hybrid", bloat_ids)
        self.assertIn("com.google.android.apps.podcasts", bloat_ids)
        self.assertNotIn("com.miui.securitycenter", bloat_ids)

        # Read-only battery drain snapshot ranks top consumer first
        self.assertEqual(report["battery_drain"][0]["target"], "u0a231")
        self.assertEqual(report["battery_drain"][0]["estimated_mah"], 142.5)

        # Markdown 3-category checklist report includes Safe, Recommended, Do Not Touch & checkboxes
        md = scan_phone.render_markdown_report(report)
        self.assertIn("## 1. SAFE", md)
        self.assertIn("## 2. RECOMMENDED", md)
        self.assertIn("## 3. DO NOT TOUCH", md)
        self.assertIn("- [ ]", md)
        self.assertIn("Battery Drain Snapshot", md)

        # SDK scoping skips max_sdk=34 rule on Android 15 (SDK 35)
        dev_sdk35 = make_redmi_note_13_in()
        dev_sdk35.props["ro.build.version.sdk"] = "35"
        report_35 = scan_phone.scan_full(MockAdbRunner([dev_sdk35]), dev_sdk35.serial)
        bloat_35 = {b["id"] for b in report_35["bloatware"]}
        self.assertNotIn("com.google.android.apps.podcasts", bloat_35)

        cats = set(report["storage"]["by_category"].keys())
        self.assertTrue(
            {"whatsapp_status", "whatsapp_sent", "whatsapp_cache", "telegram_cache", "apk_installers", "thumbnails", "duplicates"}.issubset(cats)
        )
        self.assertFalse(any("msgstore.db" in i["path"] for i in report["storage"]["items"]))
        dups = [i for i in report["storage"]["items"] if i["category"] == "duplicates"]
        self.assertEqual(len(dups), 1)
        self.assertFalse(dups[0]["auto_select"])

        perms = report["privacy"]["sensitive_permissions"]
        self.assertEqual(perms[0]["package"], "com.sketchy.loanapp")
        self.assertTrue(perms[0]["is_sideloaded"])
        # Verifies appops SYSTEM_ALERT_WINDOW fallback caught overlay permission
        self.assertTrue(
            any(p["package"] == "com.sketchy.loanapp" and p["permission"] == "android.permission.SYSTEM_ALERT_WINDOW" for p in perms)
        )
        upi = [p for p in perms if p["package"] == "com.google.android.apps.nbu.paisa.user"]
        self.assertTrue(upi and all(p["is_trusted_category"] for p in upi))

    def test_detect_device_doctor_json(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = detect_device.main(["--doctor"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["profiles_count"], 8)
        self.assertGreaterEqual(data["curated_packages_count"], 120)
        if data["adb_path"] is None:
            self.assertIn("windows", data["install_hints"])

    def test_scan_report_flag_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_md = Path(td) / "audit.md"
            dev = make_redmi_note_13_in()
            adb = MockAdbRunner([dev])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = scan_phone.main(["--serial", dev.serial, "--summary", "--report", str(out_md)], adb=adb)
            self.assertEqual(rc, 0)
            self.assertTrue(out_md.is_file())
            report_text = out_md.read_text(encoding="utf-8")
            self.assertIn("## 1. SAFE", report_text)
            self.assertIn("## 2. RECOMMENDED", report_text)
            self.assertIn("## 3. DO NOT TOUCH", report_text)
            # --summary omits full storage.items list while preserving counts/by_category
            data = json.loads(buf.getvalue())
            self.assertNotIn("items", data["storage"])
            self.assertGreater(data["storage"]["items_count"], 0)
            self.assertIn("by_category", data["storage"])


class ApplyPlanSafetyAndRestoreTest(unittest.TestCase):
    def test_dry_run_apply_snapshot_and_full_restore_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            backup_dir = Path(td)
            dev = make_redmi_note_13_in()
            adb = MockAdbRunner([dev])
            plan = {
                "serial": dev.serial,
                "user_approved": True,
                "debloat": [
                    {"id": "com.miui.msa.global", "action": "uninstall"},
                    {"id": "com.miui.analytics", "action": "disable"},
                ],
                "storage_paths": ["/sdcard/Download/old-installer.apk"],
                "trim_cache": True,
                "private_dns_preset": "adguard",
                "revoke_permissions": [
                    {"package": "com.sketchy.loanapp", "permission": "android.permission.READ_SMS"}
                ],
            }

            dry = apply_plan.execute_plan(adb, plan, dry_run=True, backup_dir=backup_dir)
            self.assertTrue(dry["dry_run"])
            self.assertIsNone(dry["snapshot_path"])
            self.assertEqual(dry["trim_cache"]["status"], "dry_run")
            self.assertIn("com.miui.msa.global", dev.installed)
            self.assertEqual(dev.settings_global["private_dns_mode"], "opportunistic")

            applied = apply_plan.execute_plan(adb, plan, dry_run=False, backup_dir=backup_dir)
            self.assertEqual(applied["trim_cache"]["status"], "ok")
            snap_path = Path(applied["snapshot_path"])
            self.assertTrue(snap_path.is_file())
            self.assertTrue(list(backup_dir.glob("restore_*.bat")))
            sh_scripts = list(backup_dir.glob("restore_*.sh"))
            self.assertTrue(sh_scripts)
            sh_text = sh_scripts[0].read_text(encoding="utf-8")
            self.assertNotIn("set -euo pipefail", sh_text)
            self.assertIn("pm install-existing", sh_text)
            self.assertNotIn("com.miui.msa.global", dev.installed)
            self.assertIn("com.miui.analytics", dev.disabled)
            self.assertNotIn("/sdcard/Download/old-installer.apk", dev.files)
            self.assertEqual(dev.settings_global["private_dns_specifier"], "dns.adguard-dns.com")
            self.assertNotIn("android.permission.READ_SMS", dev.permissions["com.sketchy.loanapp"])

            # Restore dry-run makes no changes
            r_dry = restore.restore_from_snapshot(adb, snap_path, dry_run=True)
            self.assertTrue(r_dry["dry_run"])
            self.assertNotIn("com.miui.msa.global", dev.installed)

            # Selective restore brings back ONLY requested package, leaving others & DNS untouched
            r_sel = restore.restore_from_snapshot(
                adb,
                snap_path,
                dry_run=False,
                packages={"com.miui.msa.global"},
            )
            self.assertEqual([p["id"] for p in r_sel["packages"]], ["com.miui.msa.global"])
            self.assertIn("com.miui.msa.global", dev.installed)
            self.assertIn("com.miui.analytics", dev.disabled)
            self.assertIsNone(r_sel["private_dns"])
            self.assertEqual(dev.settings_global["private_dns_specifier"], "dns.adguard-dns.com")

            # Full restore apply brings back remaining packages, DNS, and permission
            r_ok = restore.restore_from_snapshot(adb, snap_path, dry_run=False)
            self.assertTrue(all(p["status"] == "ok" for p in r_ok["packages"]))
            self.assertIn("com.miui.msa.global", dev.installed)
            self.assertNotIn("com.miui.analytics", dev.disabled)
            self.assertEqual(dev.settings_global["private_dns_mode"], "opportunistic")
            self.assertIn("android.permission.READ_SMS", dev.permissions["com.sketchy.loanapp"])

    def test_requires_user_approved_and_respects_keep_packages(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dev = make_redmi_note_13_in()
            adb = MockAdbRunner([dev])
            unapproved_plan = {
                "serial": dev.serial,
                "debloat": [{"id": "com.miui.msa.global", "action": "uninstall"}],
            }
            with self.assertRaises(ValueError):
                apply_plan.execute_plan(adb, unapproved_plan, dry_run=False, backup_dir=Path(td))
            self.assertIn("com.miui.msa.global", dev.installed)

            keep_plan = {
                "serial": dev.serial,
                "user_approved": True,
                "keep_packages": ["com.miui.analytics", "com.sketchy.loanapp"],
                "debloat": [
                    {"id": "com.miui.msa.global", "action": "uninstall"},
                    {"id": "com.miui.analytics", "action": "uninstall"},
                ],
                "revoke_permissions": [
                    {"package": "com.sketchy.loanapp", "permission": "android.permission.READ_SMS"},
                ],
            }
            res = apply_plan.execute_plan(adb, keep_plan, dry_run=False, backup_dir=Path(td))
            statuses = {d["id"]: d["status"] for d in res["debloat"]}
            self.assertEqual(statuses["com.miui.msa.global"], "ok")
            self.assertEqual(statuses["com.miui.analytics"], "kept")
            self.assertIn("com.miui.analytics", dev.installed)
            self.assertEqual(res["revoke_permissions"][0]["status"], "kept")
            self.assertIn("android.permission.READ_SMS", dev.permissions["com.sketchy.loanapp"])

    def test_hard_blocks_protected_launcher_advanced_and_unsafe_paths(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dev = make_redmi_note_13_in()
            adb = MockAdbRunner([dev])
            plan = {
                "serial": dev.serial,
                "user_approved": True,
                "debloat": [
                    {"id": "com.miui.securitycenter", "action": "uninstall"},
                    {"id": "com.google.android.apps.nbu.paisa.user", "action": "uninstall"},
                    {"id": "com.digilocker.android", "action": "uninstall"},
                    {"id": "com.miui.home", "action": "uninstall"},
                    {"id": "com.xiaomi.joyose", "action": "disable"},
                ],
                "storage_paths": [
                    "/system/bin/sh",
                    "/sdcard/../system/app",
                    "/sdcard/Download/a;rm -rf /",
                    "/sdcard/Android/media/com.whatsapp/WhatsApp/Databases/msgstore.db.crypt14",
                    "/sdcard/Android/media/com.whatsapp/WhatsApp/Databases",
                    "/sdcard/Android/media/com.whatsapp/WhatsApp/Backups",
                    "/sdcard/Android/media/com.whatsapp/WhatsApp",
                    "/sdcard/DCIM",
                    "/sdcard/DCIM/Camera",
                    "/sdcard/Download",
                    "/storage/emulated/0/Download/",
                ],
                "private_dns_custom": "bad host;id",
                "revoke_permissions": [
                    {"package": "com.sketchy.loanapp", "permission": "android.permission.READ_SMS;id"},
                    {"package": "com.google.android.apps.nbu.paisa.user", "permission": "android.permission.READ_SMS"},
                ],
            }
            res = apply_plan.execute_plan(
                adb,
                plan,
                dry_run=False,
                include_advanced=True,
                confirm_advanced=False,
                backup_dir=Path(td),
            )
            self.assertIsNone(res["snapshot_path"])
            statuses = {d["id"]: d["status"] for d in res["debloat"]}
            self.assertEqual(statuses["com.miui.securitycenter"], "blocked")
            self.assertEqual(statuses["com.google.android.apps.nbu.paisa.user"], "blocked")
            self.assertEqual(statuses["com.digilocker.android"], "blocked")
            self.assertEqual(statuses["com.miui.home"], "blocked")
            self.assertEqual(statuses["com.xiaomi.joyose"], "skipped")
            self.assertTrue(all(s["status"] == "blocked" for s in res["storage"]))
            self.assertEqual(res["private_dns"]["status"], "blocked")
            self.assertTrue(all(rp["status"] == "blocked" for rp in res["revoke_permissions"]))

    def test_example_plan_template_is_safe_and_valid(self) -> None:
        example = json.loads((REPO_ROOT / "examples" / "plan.example.json").read_text(encoding="utf-8"))
        self.assertIs(example["user_approved"], False)
        dev = make_redmi_note_13_in()
        adb = MockAdbRunner([dev])
        example["serial"] = dev.serial
        dry = apply_plan.execute_plan(adb, example, dry_run=True)
        self.assertTrue(dry["dry_run"])
        self.assertIn("com.miui.msa.global", dev.installed)

    def test_wireless_serial_snapshot_filename_windows_safe(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dev = make_redmi_note_13_in(serial="192.168.1.25:5555")
            adb = MockAdbRunner([dev])
            plan = {"serial": dev.serial, "user_approved": True, "debloat": [{"id": "com.miui.msa.global", "action": "uninstall"}]}
            applied = apply_plan.execute_plan(adb, plan, dry_run=False, backup_dir=Path(td))
            snap_name = Path(applied["snapshot_path"]).name
            self.assertNotIn(":", snap_name)
            self.assertTrue(Path(applied["snapshot_path"]).is_file())

    def test_scripts_run_cleanly_as_subprocesses(self) -> None:
        import subprocess

        for script, args in (
            ("validate_profiles.py", []),
            ("detect_device.py", ["--doctor"]),
        ):
            proc = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / script), *args],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"{script} failed: {proc.stderr}")
            if script == "detect_device.py":
                data = json.loads(proc.stdout)
                self.assertEqual(data["profiles_count"], 8)

        # Unapproved --apply must fail fast with explicit approval error even before touching ADB
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
            json.dump({"serial": "X", "debloat": [{"id": "com.miui.msa.global"}]}, tf)
            tmp_plan = Path(tf.name)
        try:
            proc = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "apply_plan.py"), "--plan", str(tmp_plan), "--apply"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("user_approved", proc.stderr)
        finally:
            tmp_plan.unlink(missing_ok=True)

        # Windows PowerShell 5.1 UTF-8 BOM plan JSON must parse cleanly (no BOM decode error)
        with tempfile.NamedTemporaryFile("wb", suffix=".json", delete=False) as tf_bom:
            payload = json.dumps({"serial": "X", "user_approved": False, "debloat": [{"id": "com.finshell.fin", "action": "disable"}]})
            tf_bom.write(b"\xef\xbb\xbf" + payload.encode("utf-8"))
            tmp_bom = Path(tf_bom.name)
        try:
            proc = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "apply_plan.py"), "--plan", str(tmp_bom), "--apply"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertNotIn("UTF-8 BOM", proc.stderr)
            self.assertIn("user_approved", proc.stderr)
        finally:
            tmp_bom.unlink(missing_ok=True)

    def test_disable_failure_and_oplus_region_detection(self) -> None:
        # Realme/OPPO region marker detection
        region, is_in = c.detect_region({"ro.vendor.oplus.regionmark": "IN"})
        self.assertEqual((region, is_in), ("IN", True))

        # Settings FallbackHome must not inflate real launcher count
        dev_fb = make_redmi_note_13_in()
        dev_fb.launchers = ["com.android.settings", "com.miui.home"]
        self.assertEqual(c.get_home_launchers(MockAdbRunner([dev_fb]), dev_fb.serial), {"com.miui.home"})

        # Ensure exit-code-0 SecurityException or silent no-op is NEVER reported as "ok"
        from _common import CommandOutput

        class SilentFailDisableAdb(MockAdbRunner):
            def shell(self, serial: str, command: str, timeout: int = 30) -> CommandOutput:
                if command.startswith("pm disable-user"):
                    return CommandOutput(0, "SecurityException: Cannot disable package", "")
                return super().shell(serial, command, timeout)

        with tempfile.TemporaryDirectory() as td:
            dev = make_redmi_note_13_in()
            adb = SilentFailDisableAdb([dev])
            res = apply_plan.execute_plan(
                adb,
                {"serial": dev.serial, "user_approved": True, "debloat": [{"id": "com.miui.msa.global", "action": "disable"}]},
                dry_run=False,
                backup_dir=Path(td),
            )
            self.assertEqual(res["debloat"][0]["status"], "error")

    def test_android17_disables_system_apps_and_runtime_fallback_on_android16(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # 1. Android 17 (API 37): system bloatware auto-switches to `disable`, user app stays `uninstall`
            dev17 = make_android17_device(serial="A17IN", sdk="37", release="17")
            adb17 = MockAdbRunner([dev17])
            report = scan_phone.scan_full(adb17, dev17.serial)
            self.assertTrue(report["android17_note"])
            self.assertTrue(report["advanced_protection_note"])
            self.assertTrue(report["private_dns_supported"])
            by_id = {b["id"]: b for b in report["bloatware"]}
            self.assertEqual(by_id["com.google.android.apps.tips"]["preferred_action"], "disable")
            self.assertEqual(by_id["com.facebook.appmanager"]["preferred_action"], "uninstall")
            # Audits new Android 17 ACCESS_LOCAL_NETWORK permission
            self.assertTrue(
                any(
                    p["package"] == "com.sketchy.lanapp" and p["permission"] == "android.permission.ACCESS_LOCAL_NETWORK"
                    for p in report["privacy"]["sensitive_permissions"]
                )
            )
            # Apply even if plan mistakenly asked to `uninstall` the Android 17 system app
            plan17 = {
                "serial": dev17.serial,
                "user_approved": True,
                "debloat": [
                    {"id": "com.google.android.apps.tips", "action": "uninstall"},
                    {"id": "com.facebook.appmanager", "action": "uninstall"},
                ],
                "private_dns_preset": "adguard",
            }
            applied17 = apply_plan.execute_plan(adb17, plan17, dry_run=False, backup_dir=Path(td))
            res17 = {d["id"]: d for d in applied17["debloat"]}
            self.assertEqual(res17["com.google.android.apps.tips"]["status"], "ok")
            self.assertEqual(res17["com.google.android.apps.tips"]["action"], "disable")
            self.assertEqual(res17["com.google.android.apps.tips"]["switched_from"], "uninstall")
            self.assertIn("com.google.android.apps.tips", dev17.disabled)
            self.assertEqual(res17["com.facebook.appmanager"]["status"], "ok")
            self.assertNotIn("com.facebook.appmanager", dev17.installed)
            self.assertEqual(applied17["private_dns"]["status"], "ok")
            # Restore re-enables system app & reinstalls user app
            restored17 = restore.restore_from_snapshot(adb17, Path(applied17["snapshot_path"]), dry_run=False)
            self.assertTrue(all(p["status"] == "ok" for p in restored17["packages"]))
            self.assertNotIn("com.google.android.apps.tips", dev17.disabled)
            self.assertIn("com.facebook.appmanager", dev17.installed)

            # 2. Android 16 (API 36) OEM backport: runtime fallback switches uninstall -> disable and updates snapshot + scripts!
            dev16 = make_android17_device(serial="A16BP", sdk="36", release="16")
            adb16 = MockAdbRunner([dev16])
            plan16 = {
                "serial": dev16.serial,
                "user_approved": True,
                "debloat": [{"id": "com.google.android.apps.tips", "action": "uninstall"}],
            }
            applied16 = apply_plan.execute_plan(adb16, plan16, dry_run=False, backup_dir=Path(td))
            self.assertEqual(applied16["debloat"][0]["status"], "ok")
            self.assertEqual(applied16["debloat"][0]["action"], "disable")
            self.assertIn("com.google.android.apps.tips", dev16.disabled)
            snap16_text = Path(applied16["snapshot_path"]).read_text(encoding="utf-8")
            self.assertEqual(json.loads(snap16_text)["packages"][0]["action"], "disable")
            sh16 = next(p for p in Path(td).glob("restore_A16BP_*.sh")).read_text(encoding="utf-8")
            self.assertIn("pm enable", sh16)

    def test_old_android7_fallbacks_and_private_dns_unsupported(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dev = make_old_android7_redmi()
            adb = MockAdbRunner([dev])

            # Falls back to `pm resolve-activity` & human-suffix `df /data`
            info = c.detect_device_dict(adb, dev.serial)
            self.assertEqual(info["launchers"], ["com.miui.home"])
            self.assertGreater(info["storage_free_bytes"], 12 * 1024**3)

            # Falls back to `ls -ln` (handles spaces in filename) & reports SDK < 26 note
            report = scan_phone.scan_full(adb, dev.serial)
            self.assertFalse(report["private_dns_supported"])
            self.assertTrue(report["old_android_note"])
            self.assertTrue(any(i["path"].endswith("old phone app.apk") for i in report["storage"]["items"]))

            # Private DNS honestly reports unsupported on Android 7 (SDK 24)
            plan = {
                "serial": dev.serial,
                "user_approved": True,
                "debloat": [{"id": "com.miui.msa.global", "action": "uninstall"}],
                "private_dns_preset": "adguard",
            }
            applied = apply_plan.execute_plan(adb, plan, dry_run=False, backup_dir=Path(td))
            self.assertEqual(applied["private_dns"]["status"], "unsupported")
            self.assertNotIn("com.miui.msa.global", dev.installed)

            # Restore falls back from `cmd package install-existing` to `pm install-existing`
            r_ok = restore.restore_from_snapshot(adb, Path(applied["snapshot_path"]), dry_run=False)
            self.assertEqual(r_ok["packages"][0]["status"], "ok")
            self.assertIn("com.miui.msa.global", dev.installed)

            # privacy.py CLI also reports unsupported cleanly on SDK < 28
            err_buf = io.StringIO()
            with contextlib.redirect_stderr(err_buf):
                rc = privacy.main(["--serial", dev.serial, "--set-dns", "adguard"], adb=adb)
            self.assertEqual(rc, 1)
            self.assertEqual(json.loads(err_buf.getvalue())["status"], "unsupported")

    def test_privacy_cli_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dev = make_redmi_note_13_in()
            adb = MockAdbRunner([dev])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = privacy.main(["--serial", dev.serial, "--set-dns", "adguard"], adb=adb)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["status"], "dry_run")
            self.assertEqual(dev.settings_global["private_dns_mode"], "opportunistic")

            # Protected package permission revocation must be blocked
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc_prot = privacy.main(
                    ["--serial", dev.serial, "--revoke", "com.google.android.apps.nbu.paisa.user:android.permission.READ_SMS", "--apply", "--backup-dir", td],
                    adb=adb,
                )
            self.assertEqual(rc_prot, 2)
            self.assertEqual(json.loads(err.getvalue())["status"], "blocked")

            # Non-protected revocation writes snapshot into custom --backup-dir
            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                rc_ok = privacy.main(
                    ["--serial", dev.serial, "--revoke", "com.sketchy.loanapp:android.permission.READ_SMS", "--apply", "--backup-dir", td],
                    adb=adb,
                )
            self.assertEqual(rc_ok, 0)
            self.assertTrue(Path(json.loads(out2.getvalue())["snapshot_path"]).parent == Path(td))


if __name__ == "__main__":
    unittest.main()
