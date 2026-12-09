# JeevaCare — Android Build Guide

## Requirements
- Android SDK Platform 35 (`compileSdk = 35`, `minSdk = 26` / Android 8.1+)
- OpenJDK 17+
- Gradle 8.9

## Build APK & Run Unit Tests
```bash
cd /home/sankar/health/android
/home/sankar/.gradle/wrapper/dists/gradle-8.9-bin/90cnw93cvbtalezasaz0blq0a/gradle-8.9/bin/gradle --offline testDebugUnitTest assembleDebug --no-daemon
```

## Output APK Location
`android/app/build/outputs/apk/debug/app-debug.apk`

## Install on Connected Android Phone (USB Debugging)
```bash
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```
Then open **JeevaCare**, enter your laptop's local Wi-Fi IP (e.g. `http://192.168.1.36:8000/api/v1`), and sign in.
