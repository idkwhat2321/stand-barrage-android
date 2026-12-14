
[app]

title = STAND BARRAGE
package.name = standbarrage
package.domain = com.solodevstudio

source.dir = .
source.include_exts = py,png,json
version = 1.0

requirements = python3==3.10.12,hostpython3==3.10.12,pygame

orientation = landscape
fullscreen = 1

icon.filename = icon.png

android.permissions = INTERNET

android.api = 36
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a

[buildozer]

log_level = 2
warn_on_root = 1
android.build_tools_version = 35.0.0
android.accept_sdk_license = True
