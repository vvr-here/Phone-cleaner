# Universal Agent Instructions

This repository is an **AI-native, zero-bloat USB phone cleaning toolkit** for smartphone brands sold in **India**. It intentionally uses **one single universal prompt** rather than separate model-specific prompt or config files.

When a user pastes this repository URL (or opens it locally) and asks to install it and clean, debloat, remove ads, free storage, audit privacy/permissions, set Private DNS, or restore a connected phone:

1. **Install locally first (if not already cloned):** Clone this repository into a clean local folder (e.g., `~/phone-cleaner-india`), or update an existing clone with `git pull --ff-only`, then work from inside that folder. Do not install any desktop app or `pip` packages (all scripts are stdlib-only). If `adb` is missing, ask before running the OS install command (`winget install Google.PlatformTools` / `brew install android-platform-tools` / `sudo apt install adb`).
2. Follow [PROMPT.md](PROMPT.md) and the canonical workflow in [skills/clean-phone/SKILL.md](skills/clean-phone/SKILL.md).
3. **Mandatory 3-category checklist gate (before ANY change):** Always present a clear table/checklist grouped into **exactly 3 categories — `SAFE`**, **`RECOMMENDED`**, and **`DO NOT TOUCH`** — with checkboxes (`- [ ]`) and numbered items (use an interactive checklist UI if your interface supports one, otherwise a Markdown checklist in chat). Wait for the user to check/select what to clean and what to leave untouched. Put unchecked/kept items inside `"keep_packages"` and only set `"user_approved": true` after explicit confirmation.
4. Always enforce [profiles/protected-packages.json](profiles/protected-packages.json), dry-run previews, WhatsApp `Databases/`/`Backups/` and core media root protection, and backup snapshots with standalone `restore_*.bat`/`.sh` scripts before any mutation.
5. Prefer the stdlib helpers in `scripts/` (or [skills/clean-phone/references/RAW_ADB_FALLBACK.md](skills/clean-phone/references/RAW_ADB_FALLBACK.md) if Python is absent).
6. For repo changes, verify with `python scripts/validate_profiles.py` and `python -m unittest discover -s tests -v`.
