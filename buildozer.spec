# Buildozer spec for Business Outreach Automation Android App
# Build with: buildozer android debug

[app]

# App info
title = Business Outreach
package.name = businessoutreach
package.domain = com.outreach.automation
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

# Version
version = 1.0.0

# Requirements
requirements = python3,kivy,kivymd,httpx,urllib3,certifi,idna,sniffio,anyio

# Android specific
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,CAMERA
android.api = 33
android.minapi = 24
android.ndk = 25b
android.sdk = 33
android.accept_sdk_license = True
android.arch = arm64-v8a

# Build settings
android.release_artifact = apk
android.debug_artifact = debug.apk
android.enable_androidx = True

# Orientation
orientation = portrait

# Fullscreen
fullscreen = 0

# Icon
# icon.filename = %(source.dir)s/assets/icon.png

# Presplash
# presplash.filename = %(source.dir)s/assets/presplash.png

# iOS (not used but required by buildozer)
ios.kivy_ios_url = https://github.com/kivy/kivy-ios
ios.kivy_ios_branch = master

# P4A (Python for Android)
p4a.branch = develop

# Log level
log_level = 2

# Warn on requirements
warn_on_root = 1
