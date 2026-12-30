<div align="center">

# Phone Cleaner India

**Clean ads, bloatware, and junk from any Indian Android phone — safely, without root, using any AI agent.**

No desktop app. No APK installs. No `pip install`. Just paste this link into your AI agent, plug in your phone via USB, and pick what to clean from a checklist.

[![License: MIT](https://img.shields.io/badge/License-MIT-2563eb.svg)](LICENSE)
[![Android 6-17](https://img.shields.io/badge/Android-6--17-16a34a.svg)](#android-version-support)
[![India Profiles](https://img.shields.io/badge/India%20Profiles-8%20Brands%20%7C%20134%20Rules-f59e0b.svg)](#supported-brands)
[![Zero Dependencies](https://img.shields.io/badge/Python-Stdlib%20Only-334155.svg)](#for-developers--power-users)

[Quick Start](#quick-start) · [Prompts Site](site/index.html) · [Supported Brands](#supported-brands) · [Android Support](#android-version-support) · [Safety](#safety-guarantees) · [FAQ](#faq)

</div>

## Quick Start

**Requirements:** USB data cable · `adb` (the AI asks before installing) · Python 3.10+ optional.

1. **Prep your phone:** Tap **Settings → About phone → Build number** (or *OS / MIUI version*) **7 times**, turn on **USB debugging** in *Developer options*, connect with a **data USB cable**, keep the screen unlocked, and tap **Allow**. *(Brand guide: [USB_DEBUGGING_SETUP.md](skills/clean-phone/references/USB_DEBUGGING_SETUP.md))*

2. **Paste this repo link into any AI agent:**

   ```text
   Install https://github.com/vvr-here/Phone-cleaner locally on my laptop, read AGENTS.md and PROMPT.md, and safely clean my connected phone.
   ```

   *(Chat-only AI without laptop access? Copy [PROMPT.md](PROMPT.md) directly, or use the Prompts Hub inside [`site/index.html`](site/index.html).)*

3. **Pick from the 3-category checklist:** The AI runs a **read-only scan** first, explains items in your language ([regional glossary](skills/clean-phone/references/REGIONAL_GLOSSARY.md)), and waits before changing anything:

   - **1. `SAFE`** (`- [ ]`) — ads, promo feeds, telemetry, spammy app stores, and safe junk.
   - **2. `RECOMMENDED`** (`- [ ]`) — optional OEM apps, partner stubs, and Private DNS ad blocking.
   - **3. `DO NOT TOUCH`** *(locked)* — OS, calls/SMS, Play Services, UPI/banks/gov IDs, WhatsApp chats/backups, Security Centers, last launcher, and `advanced` / large / duplicate files.

> **Example reply:** *"Clean all SAFE items"* · *"Clean 1, 2, 4 — keep Theme Store"* · *"Cancel"*

The AI saves a backup first, cleans only what you picked, verifies every package on-device, prints Undo instructions, and reminds you to **turn off USB Debugging**.

| Always Asked First | Hard-Protected List | 1-Click Undo |
| --- | --- | --- |
| Read-only scan + checklist before any change | 69 packages (+7 prefixes) blocked in code | Snapshot JSON + `restore_*.bat` / `.sh` scripts |

```mermaid
flowchart LR
    A["1. USB"] --> B["2. Prompt"]
    B --> C["3. Scan"]
    C --> D["4. Checklist"]
    D --> E["5. Backup & Clean"]
    E --> F["6. Undo"]
```

## Sample Checklist Preview

Example of what the AI presents and waits for you to confirm (no real device data):

```markdown
1. SAFE
   - [ ] 1. MSA System Ads        (com.miui.msa.global)   -> uninstall
   - [ ] 2. Glance Lock Screen    (com.glance.internet)   -> uninstall

2. RECOMMENDED
   - [ ] 3. System Apps Updater   (com.xiaomi.discover)   -> disable
   - [ ] 4. Private DNS (AdGuard) (dns.adguard-dns.com)   -> optional

3. DO NOT TOUCH (locked)
   - UPI, banking, DigiLocker, WhatsApp, OS, Security Centers & active launcher
```

## Supported Brands

Covers **8 brand profiles (134 rules)** and **69 protected packages (+7 prefixes)**:

- **OEMs:** **Xiaomi / Redmi / POCO** (HyperOS, MIUI) · **Samsung Galaxy** (One UI) · **Realme / OPPO / OnePlus** (Realme UI, ColorOS, OxygenOS) · **Vivo / iQOO** (FuntouchOS, OriginOS) · **Tecno / Infinix / itel** (HiOS, XOS, itel OS) · **Motorola** (MyUX, Hello UI) · **Nothing / CMF / Google Pixel / Lava / Micromax / HMD** (Nothing OS, Pixel UI, Stock Android).
- **Partner stubs:** **Meta**, **Amazon**, **Netflix**, **Opera**, **WPS**, and **Booking** preinstalls.
- **iPhone (iOS):** *Manual storage and Safari tips only — Apple blocks USB debloating.*

## Android Version Support

- **Android 6–8 (API 23–27):** Legacy fallbacks included (`disable-user` recommended on 6–7; Private DNS requires Android 9+).
- **Android 9–15 (API 28–35):** Full support — debloat, storage/WhatsApp/duplicates, Private DNS, `appops` overlay check, battery snapshot.
- **Android 16–17 (API 36–37):** Full support — keep screen unlocked for USB Protection; **Android 17** auto-switches system apps to `pm disable-user --user 0` and audits `ACCESS_LOCAL_NETWORK`.

## Safety Guarantees

| Layer | What It Prevents |
| --- | --- |
| **Checklist & Approval** | Nothing runs until you pick items; `--apply` requires `"user_approved": true`. |
| **Denylist & `keep_packages`** | Blocks OS, calls/SMS, Play Services, UPI/banks/gov IDs, WhatsApp, Security Centers, last launcher, and kept apps. |
| **Storage & Verification** | Protects WhatsApp `Databases/` / `Backups/` and core media folders; re-checks every action on-device. |
| **One-Click Undo** | Saves snapshot JSON + `restore_*.bat` / `.sh` before any change (full or `--packages`). |

> **How to Undo:** All backups stay locally in `~/.phone-cleaner-india/backups/`. Double-click `restore_*.bat` (Windows), run `restore_*.sh` (macOS/Linux), or ask your AI to restore a single app using `scripts/restore.py --snapshot <FILE> --packages pkg1,pkg2 --apply`.

Details: [SAFETY_AND_RECOVERY.md](skills/clean-phone/references/SAFETY_AND_RECOVERY.md).

## Repository Map

| Path | Purpose |
| --- | --- |
| [PROMPT.md](PROMPT.md) · [AGENTS.md](AGENTS.md) | Single universal prompt and agent entrypoint |
| [skills/clean-phone/](skills/clean-phone/SKILL.md) | Playbook + 8 guides (USB, brand quirks, storage, privacy, resale, glossary, safety, raw ADB) |
| `profiles/` | 8 India profiles, [protected-packages.json](profiles/protected-packages.json), and schema |
| `scripts/` · [examples/](examples/plan.example.json) | 7 stdlib Python helpers + safe template plan (`"user_approved": false`) |
| `site/` | 5-page static website (Prompts Hub, Why, Problems, Stages, Dev — EN/हिंदी/Hinglish, light/dark) |
| `tests/` · `.github/` | 18 mock tests + PR validation CI (Python 3.10–3.14) |

## FAQ

<details>
<summary><b>Will this delete my WhatsApp chats, photos, or UPI/banking apps?</b></summary>

No. WhatsApp `Databases/`, `Backups/`, `msgstore*`, core media folders, WhatsApp, and major Indian UPI, banking, and government ID apps are hard-blocked in code.

</details>

<details>
<summary><b>Can I restore a removed app later?</b></summary>

Yes — no factory reset needed. Ask your AI to undo it, double-click `restore_*.bat` (Windows), or run `restore_*.sh` (macOS/Linux).

</details>

<details>
<summary><b>Do I need Python or <code>adb</code> installed?</b></summary>

`adb` is required (the AI asks before installing via `winget` / `brew` / `apt`). Python 3.10+ is optional — without it, the AI uses [RAW_ADB_FALLBACK.md](skills/clean-phone/references/RAW_ADB_FALLBACK.md). On Windows, if `python` opens the Store stub, use `py -3` or `uv run python`.

</details>

<details>
<summary><b>Does Private DNS block YouTube video ads?</b></summary>

No — only in-app banners, trackers, and malicious domains system-wide. Switch it back to `off` if a public Wi-Fi login page fails to load.

</details>

## For Developers & Power Users

<details>
<summary><b>Show CLI commands, tests & GitHub Pages setup</b></summary>

```bash
python scripts/detect_device.py --doctor
python scripts/scan_phone.py --summary --report audit.md
python scripts/apply_plan.py --plan plan.json          # dry-run preview
python scripts/apply_plan.py --plan plan.json --apply  # execute approved plan
python scripts/restore.py --snapshot <FILE> --packages pkg1,pkg2 --apply
python scripts/validate_profiles.py
python -m unittest discover -s tests -v
```

**Static website hosting:** In GitHub, open **Settings → Pages → Deploy from a branch**, pick `main` and folder `/site`.

</details>

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md) (keep one universal prompt, zero bloat, and pass CI) and [SECURITY.md](SECURITY.md). Never attach personal backup snapshots, serial numbers, or audit reports to issues.

Licensed under the [MIT License](LICENSE).
