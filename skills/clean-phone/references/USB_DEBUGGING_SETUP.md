# Enabling USB Debugging & Wireless Debugging (All Indian Brands)

## Step 0 — Install `adb` (Android Platform Tools)

- **Windows:** `winget install Google.PlatformTools`
- **macOS:** `brew install android-platform-tools`
- **Linux (Ubuntu/Debian):** `sudo apt install adb`
- **Direct ZIP (Official Google Download):** https://developer.android.com/tools/releases/platform-tools
  - After extracting, place `platform-tools/` inside `./tools/platform-tools/` (auto-detected by `scripts/detect_device.py`).
  - Always verify downloaded zip integrity against the checksum shown on Google's official page:
    - Windows PowerShell: `Get-FileHash platform-tools-latest-windows.zip -Algorithm SHA256`
    - macOS / Linux: `sha256sum platform-tools-latest-*.zip`

## Step 1 — Unlock Developer Options (Tap 7 Times)

| Brand | Exact Settings Path |
| --- | --- |
| **Xiaomi / Redmi / POCO** | Settings → About phone → **OS version (HyperOS)** or **MIUI version** |
| **Samsung Galaxy** | Settings → About phone → Software information → **Build number** |
| **Realme / OPPO / OnePlus** | Settings → About device → Version → **Build number** |
| **Vivo / iQOO** | Settings → About phone → Software information → **Build number** |
| **Tecno / Infinix / itel** | Settings → My phone → **Build number** |
| **Motorola / Nothing / Pixel / Lava / HMD** | Settings → About phone → **Build number** |

## Step 2 — Turn On USB Debugging

1. Open **Developer options** (Settings → System or Additional settings).
2. Toggle **USB debugging** → **On**.
3. **Xiaomi / Redmi / POCO tip:** Also turn on **USB debugging (Security settings)** if you want to revoke permissions or disable restricted apps.
4. Plug the phone into the laptop using a **data USB cable** (many cheap cables are charge-only!).
5. Switch USB mode to **File Transfer (MTP)** if prompted.
6. Unlock the phone screen and tap **Allow** on *"Allow USB debugging?"* (tick *Always allow from this computer*).

## Step 3 — Alternative: Wireless Debugging (Android 11+, No Cable)

1. Put laptop and phone on the **same Wi-Fi network**.
2. Phone: **Developer options → Wireless debugging → On**.
3. Tap **Pair device with pairing code** and run:
   ```bash
   adb pair <IP>:<PAIR_PORT> <6_DIGIT_CODE>
   adb connect <IP>:<CONNECT_PORT>
   ```
   *(Check the main Wireless debugging screen for the connect port — it differs from the pairing port!)*

## Troubleshooting: Device Not Showing Up

- **Empty list on Windows:** Try another USB port/cable directly into the laptop (skip hubs). Check *Device Manager* for a yellow warning triangle under *Other devices* and install the official Google USB Driver or OEM USB driver (Samsung Android USB Driver, Xiaomi/OPPO/Vivo driver).
- **Shows `unauthorized`:** Unlock the phone screen; if no popup appears, tap *Developer options → Revoke USB debugging authorizations*, unplug, and replug.
- **Shows `offline`:** Run `adb kill-server && adb start-server` (PowerShell: `adb kill-server; adb start-server`).
- **Android 16 & Android 17 (Advanced Protection / USB Protection):** Keep the phone **screen unlocked** while plugging in the cable and running commands — USB Protection blocks *new* USB data connections while locked. If Advanced Protection is enabled and blocks ADB, use Wireless Debugging while unlocked (or temporarily turn off USB Protection during cleanup and re-enable afterward).
