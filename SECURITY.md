# Security Policy

## Defense-in-Depth Safety Model

1. **Prompt + Code Enforcement:** Safety rules live in `skills/clean-phone/SKILL.md` *and* are hard-enforced in `scripts/_common.py` and `scripts/apply_plan.py`.
2. **Protected Denylist:** `profiles/protected-packages.json` (plus an internal floor fallback) unconditionally blocks core Android OS, telephony, Play Services, Indian UPI/banking/government apps, OEM Security Centers, and `com.xiaomi.finddevice`.
3. **Subprocess Safety:** `adb` is always executed with `shell=False` and explicit timeouts; remote arguments use `shlex.quote`.
4. **Storage Safety:** Deletions are validated strictly inside `/sdcard/` or `/storage/emulated/0/`, reject path traversal (`..`) and shell metacharacters, and block WhatsApp `Databases/` / `Backups/` / `msgstore*`.
5. **Reversibility:** Mutating scripts default to dry-run preview mode and save backup snapshots + standalone `.bat`/`.sh` restore scripts prior to changes.

## Reporting a Vulnerability

If you discover a dangerous package entry, command-injection vector, or unintended deletion path, please report it privately via GitHub Security Advisories before opening a public issue.
