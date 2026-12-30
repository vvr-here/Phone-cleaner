# Privacy & System-Wide Ad-Blocking Guide

## 1. System-Wide Ad Blocking via Private DNS (Android 9–17)

Blocks banner ads, trackers, and malicious domains across apps and browsers — **no VPN battery drain, no root, instantly reversible**. On **Android 17 (API 37)**, Private DNS works alongside native **Encrypted Client Hello (ECH)** for even stronger privacy against network snooping.

| Preset | Mode | Hostname | Best For |
| --- | --- | --- | --- |
| `adguard` | `hostname` | `dns.adguard-dns.com` | Best default: blocks ads, trackers, and scam domains |
| `quad9` | `hostname` | `dns.quad9.net` | Malware/phishing blocking without aggressive ad blocking |
| `cloudflare` | `hostname` | `security.cloudflare-dns.com` | Fast malware blocking |
| `off` | `opportunistic` | *(cleared)* | Restore default Android Automatic DNS |

Apply safely via:
```bash
python scripts/privacy.py --serial <SERIAL> --set-dns adguard          # dry-run
python scripts/privacy.py --serial <SERIAL> --set-dns adguard --apply  # apply
```
*(Or set `private_dns_preset` inside the JSON passed to `scripts/apply_plan.py`.)*

**Honest caveat:** If a public Wi-Fi login portal (airport, hotel, college campus) stops loading, or an Indian bank/streaming app complains about no internet, switch Private DNS back to `off` (`opportunistic`). Note: Private DNS does **not** remove YouTube video ads.

## 2. Sideloaded / Unknown-Source App Audit

`scan_phone.py` checks `pm list packages -i -3` and classifies installers:
- `untrusted` — installed via browser, WhatsApp, Telegram, file manager, or package installer (`null` / `com.android.packageinstaller`). High priority for user review (common vector for Indian loan-app / APK scam malware!).
- `unknown` — third-party installer outside standard stores.
- `oem_store` — Galaxy Store, GetApps, App Market, V-Appstore, Palm Store.
- Play Store (`com.android.vending`) — omitted from warnings.

Never uninstall a user's sideloaded app automatically — **list it clearly and ask the user** whether they recognize and trust it.

## 3. Sensitive Permission Audit (OTP & Scam Protection)

Flags high-risk permissions on third-party apps:
- **High:** `READ_SMS`, `RECEIVE_SMS` (OTP theft risk), `READ_CALL_LOG`, `ACCESS_BACKGROUND_LOCATION`.
- **Medium:** `READ_CONTACTS`, `RECORD_AUDIO`, `CAMERA`, `SYSTEM_ALERT_WINDOW` (screen-overlay fraud risk; checked via both `dumpsys` and `appops` on Android 12+), and `ACCESS_LOCAL_NETWORK` (Android 17+ LAN/nearby device scanning).

Known UPI, Indian banking, messaging, and navigation apps (GPay, PhonePe, Paytm, BHIM, WhatsApp, Telegram, SBI/HDFC/ICICI/Axis/Kotak, Uber, Ola, Swiggy, Zomato, etc.) are tagged `is_trusted_category: true` so the user doesn't panic over normal SMS/location permissions. Highlight **non-trusted or sideloaded apps** holding `READ_SMS`, `RECEIVE_SMS`, or `SYSTEM_ALERT_WINDOW` first!

Revoke an approved permission via:
```bash
python scripts/privacy.py --serial <SERIAL> --revoke <PACKAGE>:<PERMISSION> --apply
```
