# Storage & WhatsApp Cleanup Guide (Chat-Safe)

Indian smartphones fill up fastest from WhatsApp forwards, status caches, old downloaded APKs, Telegram videos, and gallery thumbnails.

## Always Safe to Clean (Auto-Selectable After User Approval)

| Category | Paths Scanned | Why Safe |
| --- | --- | --- |
| `whatsapp_status` | `.../WhatsApp/Media/.Statuses`, `WhatsApp Business/Media/.Statuses` | Temporary viewed status images/videos (auto-expires anyway). |
| `whatsapp_sent` | `.../Media/WhatsApp {Images,Video,Documents,Animated Gifs,Audio}/Sent` | Duplicate copies WhatsApp saves when *you* send files (originals stay elsewhere / in chat unless user relies solely on Sent). **Briefly confirm before deleting `Sent` if user sends unique photos from camera.** |
| `whatsapp_cache` | `.../WhatsApp/.Shared`, `.../WhatsApp/.Thumbs` | Temporary thumbnail and transfer scratch files. |
| `telegram_cache` | `.../Telegram/Telegram {Images,Video,Documents}` | Cached media re-downloadable from Telegram cloud. |
| `apk_installers` | `/sdcard/Download/*.{apk,xapk,apkm}` | Leftover installers after apps are already installed. |
| `thumbnails` | `/sdcard/{DCIM,Pictures,Movies}/.thumbnails` | Android regenerates these automatically when browsing Gallery. |

> **Android 13–15 Scoped Storage Note:** Some phones block `adb shell` from reading `/sdcard/Android/data/org.telegram.messenger/...`. If so, `scan_phone.py` safely skips that folder without error; tell the user they can clear Telegram cache inside *Telegram → Settings → Data and Storage → Storage Usage*.

## Manual Review Only (Never Auto-Select)

- **`large_files` (`>= 100 MB` in `Download/`)** — Might be movies, PDFs, or important recordings. Always list filename + size and ask the user individually.
- **`duplicates` (`--find-duplicates`)** — Exact byte-size + SHA-256 matches across `Download/`, `DCIM/Camera/`, `Pictures/`, and WhatsApp media. The script always keeps **1 copy** and only flags extra copies for user review.

## Strictly Forbidden Paths (Hard-Blocked in Code)

- **NEVER delete** anything inside:
  - `.../WhatsApp/Databases/` (`msgstore*.db.crypt*`)
  - `.../WhatsApp/Backups/`
  - Any path outside `/sdcard/` or `/storage/emulated/0/`
  - Any path containing `..` or shell metacharacters

## Extra Tip for Users After Cleaning
Recommend opening **WhatsApp → Settings → Storage and data → Manage storage** once in a while to clear massive forwarded group videos directly inside WhatsApp's own UI without breaking chat thumbnails.
