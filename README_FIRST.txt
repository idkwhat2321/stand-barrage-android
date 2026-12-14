# STAND BARRAGE — Android build starter

Developer: Solo Dev Studio  
App ID: `com.solodevstudio.standbarrage`  
Version: `1.0`

## What's included
- `main.py` — the Pygame game source that was tested in Pydroid 3.
- `icon.png` — 512×512 app icon.
- `buildozer.spec` — Android packaging settings.
- `.github/workflows/android-apk.yml` — a manual GitHub Actions workflow to build a **debug APK** in the cloud.

## Build from an Android phone
1. Extract this ZIP on your phone.
2. Sign in to GitHub in your browser and create a **new public or private repository** named `stand-barrage-android`.
3. Upload the extracted project files and folders into the repository's main branch. Keep the `.github/workflows/android-apk.yml` path exactly as shown.
4. Open the repository's **Actions** tab.
5. Select **Build STAND BARRAGE Android APK**.
6. Tap **Run workflow** and wait for the job to finish.
7. Open the completed run and download the artifact named `STAND-BARRAGE-Android-APK`.

## Important testing notes
- This is a first cloud-build configuration, not a finished APK. Pygame Android packaging uses a native SDL2 build recipe; some Pygame functions may need Android-specific fixes.
- Install the resulting debug APK on your Android 12 phone and test the menu, touch controls, gameplay, pause, and saving before we prepare a public release.
- Do not upload a debug APK to Google Play as the final release.
- The package ID `com.solodevstudio.standbarrage` should not be changed after publishing.
- The AAB release for Google Play requires a properly signed release build. Keep your signing key private and never send it to anyone.

## Current Play target
The project is configured for target API 36 and minimum API 23. Google Play's current new-app requirement is API 36 from 31 August 2026. Android 12 is API 31, so the minimum API setting includes your phone.
