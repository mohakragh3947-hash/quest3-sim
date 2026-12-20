# Android App Packaging — Quest 3 · Horizon OS Sim

This project ships as a **landscape Cardboard VR web app** and can run on
Android in three ways, in increasing order of "app-ness":

| Option | What you get | Build needed? |
| --- | --- | --- |
| **A. PWA install** (install-to-home-screen) | Fullscreen app window, home-screen icon, offline shell + offline hand tracking | No — install straight from Chrome |
| **B. Capacitor APK/AAB** (this repo's `android/` project) | A real Android app (`.apk` / `.aab`), immersive fullscreen, keep-screen-on, camera permission wired | Yes — Android Studio, Gradle, or the included GitHub Actions workflow (CI builds the APK for you) |
| **C. Trusted Web Activity (bubblewrap)** | Play-Store shell around the deployed HTTPS site | Yes — optional, see below |

All existing features are identical in every option: gaze-and-dwell,
360° wall anchoring + persistence, Re-Align to Wall, split-screen stereo
with barrel distortion, center-fixed gaze reticle, camera hand tracking
(point / pinch / drag / two-hand scale / palm menu), poke air-typing,
Smooth & High-FPS performance modes, Movie Theatre (YouTube + local
video import).

---

## What was added and where

| File | Purpose |
| --- | --- |
| `public/manifest.webmanifest` | PWA manifest — `display: fullscreen`, `orientation: landscape`, maskable icons, theme `#05060a` |
| `public/sw.js` | Service worker — offline app shell (network-first navigation), cache-first for hashed assets + the ~27 MB self-hosted MediaPipe model/WASM (hand tracking works offline), stale-while-revalidate for the rest |
| `public/icons/*` | PWA icons (192/512, maskable variants, Apple touch icon) |
| `src/components/pwa/PwaRegister.tsx` | Registers the SW (production + secure context only, never in `next dev`) |
| `src/app/layout.tsx` | Manifest link, `theme-color`, `user-scalable=no`, `viewport-fit=cover`, Apple web-app metas |
| `src/components/vr/Environment.tsx` | Android lifecycle: passthrough `<video>` pauses when the app is hidden and resumes (play-nudge) on `visibilitychange` / `pageshow` |
| `capacitor.config.ts` | Capacitor config — `webDir: out`, `androidScheme: https` (secure-context WebView), appId `com.horizon.quest3sim` |
| `android/` | Complete Capacitor Android project (pre-configured: CAMERA permission, `sensorLandscape`, immersive sticky + keep-screen-on, custom launcher icons + splash screens) |
| `android-res/` | Source PNGs used to generate the launcher icons / splash (regenerate via `scripts/gen_android_icons.py` + `scripts/apply_android_res.py`) |
| `.github/workflows/build-apk.yml` | CI: JDK 21 (Temurin) + Android SDK + Node 22 → `npm ci` → `build:android` → `./gradlew assembleDebug` → `app-debug.apk` workflow artifact (plus a signed `app-release.apk` when repo secrets are set) |
| `android/app/build.gradle` | Optional release signing — `android/keystore.properties` or `KEYSTORE_FILE` / `KEYSTORE_PASSWORD` / `KEY_ALIAS` / `KEY_PASSWORD` env vars; release stays unsigned when absent, nothing hardcoded |
| `.gitignore` + `android/.gitignore` | `*.jks`, `*.keystore`, `keystore.properties` ignored — signing material can never be committed by accident |

`package.json` scripts:

```bash
npm run build:static   # STATIC_EXPORT=1 next build  → out/
npm run cap:sync       # copy out/ into android/ + refresh Capacitor config
npm run build:android  # both of the above in one command
```

---

## Option A — Install as a PWA (no build)

Requirements: the deployed HTTPS URL (e.g.
`https://quest3-horizon-gaze-bw8q.zai-ai.site`), Android Chrome / Edge /
Samsung Internet.

1. Open the URL in the browser on the phone.
2. Menu (⋮) → **Install app** (or "Add to Home screen").
   Chrome may also show an install banner on second visit.
3. Launch from the home screen: the app opens **fullscreen, landscape**
   (`display: fullscreen` + `orientation: landscape` from the manifest).
4. First use: allow the **Camera** prompt once (passthrough + hand
   tracking). On Android no motion permission is needed — the gyroscope
   `deviceorientation` API works without a prompt (unlike iOS Safari).

The service worker makes the app shell and the hand-tracking model work
**offline** after the first visit. Only YouTube playback and the CDN
fallbacks need the network. Local video files keep working offline.

---

## Option B — Build the Android app (Capacitor)

The `android/` directory is a ready Capacitor project; the only thing it
cannot do in this workspace is compile (no Android SDK here). Build it on
any machine with the toolchain below.

### Prerequisites

- **Node.js 20+** (for `npm`/`cap`)
- **JDK 21** (Android Gradle Plugin 8.7+ requirement — JDK 17 will fail)
- **Android Studio** (Ladybug or newer) with SDK 36/37, or standalone
  command-line tools + SDK 36/37
- A device with **USB debugging** enabled (or an emulator — camera
  passthrough needs a real device or an emulator with a virtual scene
  camera)

### Build steps

```bash
# 1. install web dependencies
npm install

# 2. build the static web app + copy it into the Android project
npm run build:android        # = STATIC_EXPORT=1 next build && cap sync android

# 3a. build a debug APK from the command line
cd android
./gradlew assembleDebug      # → android/app/build/outputs/apk/debug/app-debug.apk

# 3b. or open in Android Studio
#    Android Studio → Open → select the android/ folder → Run ▶ on your device

# 4. install on a connected device
adb install app/build/outputs/apk/debug/app-debug.apk
```

### Signed release builds (optional)

Release signing is wired into `android/app/build.gradle` and activates
only when a complete set of signing material is found — with nothing
configured, `assembleRelease` / `bundleRelease` keep producing the usual
unsigned outputs. Nothing is hardcoded and no keystore is committed.

Two interchangeable sources (first match wins per field):

**1. `android/keystore.properties`** — convenient for local builds; the
file is git-ignored:

```properties
storeFile=release.keystore      # path relative to android/
storePassword=your-store-password
keyAlias=quest3
keyPassword=your-key-password
```

**2. Environment variables** — used by CI and headless machines:

`KEYSTORE_FILE` · `KEYSTORE_PASSWORD` · `KEY_ALIAS` · `KEY_PASSWORD`

One-time keystore creation:

```bash
keytool -genkey -v -keystore android/release.keystore -alias quest3 \
        -keyalg RSA -keysize 2048 -validity 10000
```

Then build signed outputs locally:

```bash
cd android
./gradlew assembleRelease   # → app/build/outputs/apk/release/app-release.apk
./gradlew bundleRelease     # → app/build/outputs/bundle/release/app-release.aab (Play Store)
```

Safety: `*.jks`, `*.keystore` and `keystore.properties` are ignored by
both `.gitignore` files, so signing material cannot be committed by
accident. To get a signed APK without any local toolchain, use the CI
secrets route described in "CI — GitHub Actions builds the APK for you"
below.

Notes:

- **First launch on a device**: the app shows the Android camera
  permission dialog when the passthrough environment (or hand tracking)
  first starts. This is the `CAMERA` permission declared in
  `AndroidManifest.xml` — Capacitor's WebView plumbing forwards the
  in-page `getUserMedia` request to it automatically.
- **Changing the app id / name**: edit `appId`/`appName` in
  `capacitor.config.ts`, then `npx cap sync android` (it rewrites
  `applicationId` in `android/app/build.gradle`, the Java package
  structure and `strings.xml`). Do it before publishing.
- **Why the APK is ~30 MB**: the full MediaPipe hand-tracking model +
  WASM runtime ships inside the app so hand tracking works completely
  offline (no CDN needed). The web assets are copied to
  `android/app/src/main/assets/public/` by `cap sync` (git-ignored;
  regenerated by every `npm run build:android`).

### Android configuration already wired in the native project

| Item | Where | Value |
| --- | --- | --- |
| Camera permission | `AndroidManifest.xml` | `<uses-permission android:name="android.permission.CAMERA"/>` (prompted on first use) |
| Orientation | `AndroidManifest.xml` (activity) | `android:screenOrientation="sensorLandscape"` |
| GPU rendering | `AndroidManifest.xml` (application) | `android:hardwareAccelerated="true"` |
| Immersive fullscreen | `MainActivity.java` | sticky immersive system bars, re-applied on focus regain |
| Screen never sleeps | `MainActivity.java` | `FLAG_KEEP_SCREEN_ON` (Cardboard use) |
| Secure context | `capacitor.config.ts` | `androidScheme: "https"` → origin `https://localhost`, so `getUserMedia` + service worker behave like production |
| Launcher icons | `res/mipmap-*` + `mipmap-anydpi-v26` | adaptive icon (dark background + headset foreground), legacy square/round PNGs for API < 26 |
| Splash screens | `res/drawable*/splash.png` | dark gradient + headset logo, all densities, land + port |
| Internet | `AndroidManifest.xml` | `INTERNET` (YouTube, CDN fallback) |

No storage permission is required: local video import uses the Android
system file picker (Storage Access Framework) through the WebView's file
chooser, which Capacitor implements. The gyroscope/magnetometer
(`deviceorientation`) needs no Android permission.

### CI — GitHub Actions builds the APK for you

`.github/workflows/build-apk.yml` runs the whole Option B pipeline on
GitHub's runners: JDK 21 (Temurin) + Android SDK + Node 22 → `npm ci` →
`npm run build:android` (static export + `cap sync`) →
`./gradlew assembleDebug` → **`app-debug.apk`** is uploaded as a
downloadable workflow artifact. If the four signing secrets below are
configured, the same run also produces the signed **`app-release.apk`**.

**Trigger a build**

- Manual: repo **Actions** tab → **Build Android APK** → *Run workflow*
  → branch `main` → *Run workflow*.
- Automatic: every push to `main`, and every tag push matching `v*`
  (`git tag v1.0.0 && git push origin v1.0.0`).

Actions requires the project to live on GitHub — push this repository to
GitHub first (the workflow file ships with the repo; nothing else to set
up). First run ≈ 10–15 min; later runs are faster thanks to the npm and
Gradle caches.

**Download the APK**

1. Open the finished run in the **Actions** tab (green check).
2. Scroll down to the **Artifacts** section.
3. Download `app-debug-apk` (or `app-release-apk`) — a `.zip` containing
   `app-debug.apk` / `app-release.apk` — and unzip it.

**Install on Android**

- **ADB** (recommended for development): enable *Developer options →
  USB debugging*, connect the phone, then:

  ```bash
  adb install app-debug.apk
  ```

- **Sideload without a computer**: copy the APK onto the phone (USB
  transfer, Drive, …) and tap it in the Files app. Android blocks
  installs from unknown sources until you allow it once:
  **Settings → Apps → Special app access → Install unknown apps →**
  enable it **for the app you opened the APK with** (your file manager /
  Drive / Chrome). The install sheet may ask again — choose
  *Install anyway* (debug APKs are self-signed, so Play Protect can show
  an extra warning).
- First launch: allow the **Camera** prompt (passthrough + hand
  tracking). Everything else behaves exactly like a locally built APK.

**Optional: signed release APK from CI**

Configure four secrets under repo **Settings → Secrets and variables →
Actions**:

| Secret | Value |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | your keystore, base64-encoded: `base64 -w0 android/release.keystore` (macOS: `base64 -i android/release.keystore`) |
| `ANDROID_KEYSTORE_PASSWORD` | the keystore password (`storePassword`) |
| `ANDROID_KEY_ALIAS` | the key alias, e.g. `quest3` |
| `ANDROID_KEY_PASSWORD` | the key password (`keyPassword`) |

With all four present, every workflow run additionally decodes the
keystore to a runner-local file (it is never stored in the repo), runs
`./gradlew assembleRelease` with the `KEYSTORE_*` environment variables
and uploads the signed `app-release-apk` artifact. Missing secrets
simply skip the release build — the debug APK is always produced.

---

## Option C — Trusted Web Activity (optional)

A TWA wraps the **deployed HTTPS site** in a Play-Store app with no
WebView address bar, using the PWA manifest from Option A:

```bash
npm install -g @bubblewrap/cli
bubblewrap init --manifest https://quest3-horizon-gaze-bw8q.zai-ai.site/manifest.webmanifest
bubblewrap debug   # install the debug APK on a device
bubblewrap build   # signed app bundle for the Play Store
```

For Chrome to remove the address bar, publish Digital Asset Links at
`https://<your-domain>/.well-known/assetlinks.json` containing your
app's SHA-256 certificate fingerprint (bubblewrap prints the exact file
to upload after `bubblewrap build`). Until that file is live the TWA
shows a Chrome URL bar — the app still works. With the deployed site,
`assetlinks.json` would go into `public/.well-known/` and be shipped by
the static build.

---

## Android lifecycle — what is wired

| Event | Behavior |
| --- | --- |
| App backgrounded (`visibilitychange` → hidden) | passthrough `<video>` paused (no frame decode), hand-tracking inference already idles (its loop returns early while hidden), gaze dwell is suspended, settings/cinema placement **persisted immediately** (throttled writer flushed) |
| App returns (`visibilitychange` → visible, `pageshow`) | passthrough `<video>` resumed with a `play()` nudge (the stereo mirror eye follows automatically — it shares the same MediaStream and syncs off the play event), gyro accumulator **re-baselined** so the head pose never jumps, dwell resumes cleanly |
| App killed / device rebooted | localStorage persistence restores windows, theatre wall spot, performance + hand-tracking settings, restore notices toast in |
| Timer/leak hygiene | every rAF loop, MutationObserver, media listener, interval and camera track is torn down in its effect cleanup — verified for the stereo mirror, gaze engine, hand engine, camera stream and theatre players |

---

## Performance on Android devices

Everything from the existing performance work carries over unchanged:

- **GPU-friendly transforms** — all motion is `transform:`/`opacity`
  compositing; no layout-thrashing animation paths.
- **Throttled hand inference** — MediaPipe runs off the main render
  cadence: ~30 Hz full quality, ~24 Hz High-FPS mode, ~15 Hz Smooth
  Mode, ~12 Hz idle; the overlay is plain DOM/SVG with per-element
  change gating so the stereo mirror (live DOM clone) stays in sync at
  ~25 Hz (High-FPS) / ~14 Hz (Smooth).
- **Smooth Mode / High-FPS (Ultra-Light)** — backdrop blur, scanline
  blends, particles, vignettes and the barrel lens filter pause; the
  camera capture constraints switch in place via `applyConstraints`
  (60 fps ideal in High-FPS mode on capable sensors).
- **Single shared camera stream** — the hand tracker runs on the
  passthrough `<video>` itself; a second `getUserMedia` is never opened.

Recommended floor: **Android WebView / Chrome 100+** (SIMD WASM + modern
WebGL). The hand tracker also has a no-SIMD WASM fallback, and falls
back from GPU to CPU delegate automatically if WebGL fails. On mid-range
phones, enabling **Smooth Mode** (Quick Controls) is the intended
Cardboard viewing configuration.

---

## Known Android WebView / browser limitations

1. **YouTube in the Movie Theatre needs the network** — the embedded
   player is an iframe (never cached, by design). Local video files and
   all local/panorama environments work fully offline.
2. **Camera-in-WebView quirks on old devices** — some OEM WebViews (or
   battery-saver modes) cap `getUserMedia` to low frame rates regardless
   of the requested 30/60 fps; the app degrades gracefully (the
   passthrough keeps working, hand tracking just gets choppier — its Hz
   readout in Settings ▸ Input shows the real rate).
3. **`deviceorientation` in WebView** works without any permission on
   Android, but a handful of OEM WebViews deliver low-rate (~15 Hz)
   orientation events; head tracking still works, panning is just
   slightly stepped. Chrome PWA (Option A) is unaffected.
4. **Backgrounded camera release**: Android may fully release the camera
   while the app is backgrounded (e.g. another camera app takes it). On
   return the app re-attaches automatically when it still owns the
   stream; if the system killed the track, switching environments away
   from Passthrough and back (or toggling Hand Tracking) re-acquires it.
5. **Emulators**: camera passthrough + hand tracking need the emulator's
   virtual scene camera; gesture accuracy is only meaningful on a real
   device. All other features (gaze-dwell, stereo, theatre) are fully
   usable on emulators.
6. **PWA fullscreen on tablets/ChromeOS**: `display: fullscreen` is
   honored; on some launchers the maskable icon gets an extra shape
   mask — the icon art keeps its safe zone for that reason.
7. **Service-worker cache size**: the offline MediaPipe cache is ~27 MB
   (model + WASM). It is stored once by the browser/WebView and reused;
   it can be cleared like any site data if storage is tight. The
   Capacitor build (Option B) does **not** depend on it — assets are
   bundled in the APK.

---

## Verification checklist (this packaging round)

- [x] `STATIC_EXPORT=1 npm run build` passes; `out/` contains
      `manifest.webmanifest`, `sw.js`, `icons/` and the MediaPipe bundle
- [x] `sw.js` is valid JS (`node --check`), manifest is valid JSON,
      all icons present at the manifest-declared sizes
- [x] `index.html` carries `<link rel="manifest">`, `theme-color`,
      `user-scalable=no`, `viewport-fit=cover`
- [x] `npx cap sync android` succeeds; web assets land in
      `android/app/src/main/assets/public/`
- [x] Edited Android XMLs are well-formed; manifest declares CAMERA +
      `sensorLandscape`; MainActivity wires immersive + keep-screen-on
- [x] Launcher icons + adaptive icon + splash replaced at every density
- [x] No existing feature files touched beyond the lifecycle nudge in
      `Environment.tsx` (additive `useEffect`), the metadata block in
      `layout.tsx`, and the `<PwaRegister/>` mount in `page.tsx`
- [x] `.github/workflows/build-apk.yml` parses as valid YAML (PyYAML) —
      `workflow_dispatch` + push to `main` / `v*` triggers, artifact paths
      match the Gradle outputs (`app/build/outputs/apk/...`)
- [x] `android/app/build.gradle` signing block evaluates cleanly in the
      Gradle configuration phase (local `./gradlew` run reaches the
      expected missing-Android-SDK stop of this SDK-less workspace with
      no script errors); unsigned release remains the default without
      signing material
- [x] No keystore, password or secret anywhere in the repo;
      `*.jks` / `*.keystore` / `keystore.properties` ignored at the root
      and inside `android/`
- [ ] On-device: install debug APK (requires Android Studio on your
      machine — steps above), grant camera, verify gaze-dwell, stereo,
      hand tracking, poke typing, theatre, background/return cycle

*(The unchecked item needs real Android hardware + SDK, which this
workspace does not have.)*
