<div align="center">

# Phone Cleaner India

**Clean ads, bloatware, and junk from any Indian Android phone — safely, without root, using any AI agent.**

No desktop app. No APK installs. No `pip install`. Just paste this link into your AI agent, plug in your phone via USB, and pick what to clean from a checklist.

[![License: MIT](https://img.shields.io/badge/License-MIT-2563eb.svg)](LICENSE)
[![Android 6-17](https://img.shields.io/badge/Android-6--17-16a34a.svg)](#android-version-support)
[![India Profiles](https://img.shields.io/badge/India%20Profiles-8%20Brands%20%7C%20134%20Rules-f59e0b.svg)](#supported-brands)
[![Zero Dependencies](https://img.shields.io/badge/Python-Stdlib%20Only-334155.svg)](#for-developers--power-users)

[Quick Start](#quick-start) · [Supported Brands](#supported-brands) · [Android Support](#android-version-support) · [Safety](#safety-guarantees) · [FAQ](#faq)

</div>

---

## Quick Start

1. **Prep your phone:** Tap **Settings → About phone → Build number** (or *OS / MIUI version*) **7 times**, enable **USB debugging** in *Developer options*, connect with a **data USB cable**, keep the screen unlocked, and tap **Allow**. *(Brand guide: [USB_DEBUGGING_SETUP.md](skills/clean-phone/references/USB_DEBUGGING_SETUP.md))*
2. **Paste this repo link into any AI agent:**
   ```text
   Install <THIS_GITHUB_REPO_URL> locally on my laptop, read AGENTS.md and PROMPT.md, and safely clean my connected phone.
   ```
   *(Chat-only AI without laptop access? Paste [PROMPT.md](PROMPT.md) directly instead.)*
3. **Pick from the checklist:** The AI runs a **read-only scan** first, explains results in your language ([regional glossary](skills/clean-phone/references/REGIONAL_GLOSSARY.md)), and waits for you to choose from **3 categories**:
   - **1. `SAFE`** (`- [ ]`) — ads, promo feeds, telemetry, spammy app stores, and safe junk.
   - **2. `RECOMMENDED`** (`- [ ]`) — optional OEM apps, partner stubs, and Private DNS ad blocking.
   - **3. `DO NOT TOUCH`** *(locked)* — OS, calls/SMS, Play Services, UPI/banks/gov IDs, WhatsApp chats/backups, Security Centers, last launcher, and `advanced` / large / duplicate files.

Reply like *"Clean all SAFE items"* or *"Clean 1, 2, 4 — keep Theme Store"* (or *"Cancel"*). The AI backs up first, cleans only what you picked, verifies every result on-device, prints Undo instructions, and reminds you to **turn off USB Debugging**.

```mermaid
flowchart LR
    A["USB Connect"] --> B["Paste Repo Link"]
    B --> C["Read-Only Scan"]
    C --> D["3-Category Checklist"]
    D --> E["Backup, Clean & Verify"]
    E --> F["1-Click Undo"]
```

---

## Supported Brands

Covers **8 brand profiles (134 rules)** and **69 protected packages (+7 prefixes)**: **Xiaomi**, **Redmi**, **POCO** (HyperOS/MIUI), **Samsung Galaxy** (One UI), **Realme**, **OPPO**, **OnePlus** (Realme UI/ColorOS/OxygenOS), **Vivo**, **iQOO** (FuntouchOS/OriginOS), **Tecno**, **Infinix**, **itel** (HiOS/XOS/itel OS), **Motorola** (MyUX/Hello UI), **Nothing**, **CMF**, **Google Pixel**, **Lava**, **Micromax**, and **HMD**, plus cross-brand **Meta**, **Amazon**, **Netflix**, **Opera**, **WPS**, and **Booking** partner stubs. *(**iPhone / iOS:** manual storage and Safari tips only — Apple blocks USB debloating.)*

---

## Android Version Support

- **Android 6–8 (API 23–27):** Legacy fallbacks included (`disable-user` recommended on 6–7; Private DNS needs Android 9+).
- **Android 9–15 (API 28–35):** Full support — debloat, storage/WhatsApp/duplicates, Private DNS, `appops` overlay check, battery snapshot.
- **Android 16–17 (API 36–37):** Full support — keep screen unlocked for USB Protection; **Android 17** auto-switches system apps to `pm disable-user --user 0` and audits `ACCESS_LOCAL_NETWORK`.

---

## Safety Guarantees

| Layer | What It Prevents |
| --- | --- |
| **Checklist & Approval** | Nothing runs until you pick items; `--apply` requires `"user_approved": true`. |
| **Denylist & `keep_packages`** | Blocks OS, calls/SMS, Play Services, UPI/banks/gov IDs, WhatsApp, Security Centers, last launcher, and kept apps. |
| **Storage & Verification** | Protects WhatsApp `Databases/`/`Backups/` and core media folders; re-checks every action on-device. |
| **One-Click Undo** | Saves snapshot JSON + `restore_*.bat`/`.sh` in `~/.phone-cleaner-india/backups/` (full or `--packages`). |

Details: [SAFETY_AND_RECOVERY.md](skills/clean-phone/references/SAFETY_AND_RECOVERY.md).

---

## Repository Map

| Path | Purpose |
| --- | --- |
| [PROMPT.md](PROMPT.md) · [AGENTS.md](AGENTS.md) | Universal prompt and agent entrypoint |
| [skills/clean-phone/](skills/clean-phone/SKILL.md) | Playbook + 8 guides (USB, brand quirks, storage, privacy, resale, glossary, safety, raw ADB) |
| `profiles/` | 8 India profiles, [protected-packages.json](profiles/protected-packages.json), and schema |
| `scripts/` · [examples/](examples/plan.example.json) | 7 stdlib Python helpers + safe template plan |
| `tests/` · `.github/` | 18 mock tests + PR validation CI (Python 3.10–3.14) |

---

## FAQ

<details>
<summary><b>Will this delete my WhatsApp chats, photos, or UPI/banking apps?</b></summary>
<br>No. WhatsApp <code>Databases/</code>, <code>Backups/</code>, <code>msgstore*</code>, personal media folders, WhatsApp, and major Indian UPI, banking, and government ID apps are hard-blocked in code.
</details>

<details>
<summary><b>Can I restore a removed app later?</b></summary>
<br>Yes — no factory reset needed. Ask your AI to undo it, double-click <code>restore_*.bat</code> (Windows), or run <code>restore_*.sh</code> (macOS/Linux).
</details>

<details>
<summary><b>Do I need Python or <code>adb</code> installed?</b></summary>
<br><code>adb</code> is required (the AI asks before installing via <code>winget</code> / <code>brew</code> / <code>apt</code>). Python 3.10+ is optional — without it, the AI uses <a href="skills/clean-phone/references/RAW_ADB_FALLBACK.md">RAW_ADB_FALLBACK.md</a>. On Windows, if <code>python</code> hits the Store stub, use <code>py -3</code> or <code>uv run python</code>.
</details>

<details>
<summary><b>Does Private DNS block YouTube video ads?</b></summary>
<br>No — only in-app banners, trackers, and malicious domains system-wide. Switch it back to <code>off</code> if a public Wi-Fi login page fails to load.
</details>

---

## For Developers & Power Users

<details>
<summary><b>Show CLI commands & tests</b></summary>
<br>

```bash
python scripts/detect_device.py --doctor
python scripts/scan_phone.py --summary --report audit.md
python scripts/apply_plan.py --plan plan.json          # dry-run preview
python scripts/apply_plan.py --plan plan.json --apply  # execute approved plan
python scripts/restore.py --snapshot <FILE> --packages pkg1,pkg2 --apply
python scripts/validate_profiles.py
python -m unittest discover -s tests -v
```

</details>

---

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md) (keep one universal prompt, zero bloat, and pass CI) and [SECURITY.md](SECURITY.md). Never attach personal backup snapshots, serial numbers, or audit reports to issues.

Licensed under the [MIT License](LICENSE).
