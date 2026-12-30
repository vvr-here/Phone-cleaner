# India Brand Quirks & Extra In-Phone Ad Toggles

ADB debloating removes bloatware packages, while a few OEM ad banners are controlled by settings toggles that only take 15 seconds manually. Share the relevant section for the detected phone after cleaning.

## Xiaomi / Redmi / POCO (HyperOS / MIUI)
- **NEVER remove** `com.miui.securitycenter`, `com.miui.powerkeeper`, `com.lbe.security.miui`, or `com.xiaomi.finddevice` — doing so can cause a **bootloop**.
- If `pm disable-user` or `pm revoke` returns `SecurityException`, ask the user to enable **Developer options → USB debugging (Security settings)** temporarily (Xiaomi requires a Mi account + active SIM during toggle), or fall back to `pm uninstall -k --user 0` where permitted.
- **Manual toggles worth turning off:**
  - *Settings → Fingerprints, face data & screen lock → Authorization & revocation* → toggle off **msa** and **System Daemon** (if still listed).
  - *Security app → Settings → Receive recommendations* → Off.
  - *File Manager → Settings → About → Recommendations* → Off.
  - *Lock Screen → Glance for Mi* → Off (if not removed).

## Samsung Galaxy (One UI)
- Budget Indian **M / F / A** series frequently bundle **AppCloud / ironSource** (`com.aura.oobe.samsung.gl`, `com.dti.samsung`) which prompts to install games after software updates — removing these via `safe` stops it.
- Keep **Knox core** (`com.samsung.android.kgclient`, `com.samsung.android.knox.containercore`), **Samsung Keyboard**, and **Samsung Dialer/Messages** untouched.
- **Manual toggle:** *Settings → Security & privacy → More privacy settings → Send diagnostic data* → Off; *Galaxy Store → Notifications* → Off.

## Realme / OPPO / OnePlus (Realme UI / ColorOS / OxygenOS)
- **Hot Apps / Hot Games** folders are powered by `com.opos.cs` and `com.heytap.market`. Remove those first.
- Never remove `com.coloros.safecenter` or `com.oplus.safecenter`.
- On some ColorOS builds, *Developer options → Disable permission monitoring* must be toggled ON if `pm revoke` fails.
- **Manual toggle:** *Settings → Additional settings → System services → Enhanced Intelligent Services* → Off; *App Market / Theme Store* promo alerts → Off; *Home screen → Lock Screen Magazine* → Off.

## Vivo / iQOO (FuntouchOS / OriginOS)
- Remove `com.vivo.appstore`, `com.vivo.browser`, `com.vivo.website`, and `com.vivo.magazine` for the biggest notification cleanup.
- Never remove `com.vivo.safecenter`.
- Some Vivo builds restrict uninstalling specific system apps via ADB; `pm disable-user --user 0` often works instead (report cleanly if Vivo blocks a package — do not force).
- **Manual toggle:** *Settings → Lock screen & wallpaper → Lock screen settings → Lock screen poster* → Off; *Home screen settings → Hot Apps / Hot Games* → Off.

## Tecno / Infinix / itel (HiOS / XOS / itel OS)
- High notification spam usually comes from **Palm Store**, **AHA Games**, **Phoenix Browser**, and **Lock Screen Magazine**.
- **NEVER remove** `com.transsion.phonemaster` — it breaks permission management and freezes settings on several builds.
- Some HiOS builds ship multiple promo updaters; check both `uninstall` and `disable` gracefully.

## Motorola (MyUX / Hello UI)
- Older Moto phones are very clean, while newer budget **Moto G/E** phones in India often include **Glance** (`com.glance.lockscreenM`), **Taboola Live Lock Screen** (`com.taboola.mip`), and **Moto App Recommendations** (`com.motorola.brapps`).
- Never remove Moto Display / Moto Actions packages — users love chop-for-flashlight and twist-for-camera!

## Nothing / CMF / Google Pixel / Lava / Micromax / HMD
- These ship near-stock Android with minimal OEM bloat. Do not invent or aggressively strip system apps; focus primarily on `common-india-bloat.json` (Meta/Amazon/Netflix stubs), **storage/WhatsApp cleanup**, **Private DNS ad blocking**, and **sideloaded app review**.
