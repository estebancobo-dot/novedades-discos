#!/usr/bin/env bash
# Arranca un Android entero (Chrome de verdad, pantalla de 1080 × 2400 como la del móvil del usuario) en la máquina de GitHub. Mensaje 724.
set -euo pipefail
IMAGEN="system-images;android-35;google_apis;x86_64"
SDK="${ANDROID_HOME:?}"; PATH="$SDK/cmdline-tools/latest/bin:$SDK/platform-tools:$SDK/emulator:$PATH"
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm4all.rules > /dev/null
sudo udevadm control --reload-rules; sudo udevadm trigger --name-match=kvm
sdkmanager "emulator" "platform-tools" "$IMAGEN" > /tmp/sdk.txt || { tail -20 /tmp/sdk.txt; exit 1; }
avdmanager create avd -n movil -k "$IMAGEN" -d pixel_7 --force <<< no > /dev/null
nohup emulator -avd movil -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -cores 4 -memory 6144 > /tmp/emulador.txt 2>&1 &
timeout 120 adb wait-for-device
for _ in $(seq 120); do [ "$(adb shell getprop sys.boot_completed 2> /dev/null | tr -d '\r')" = 1 ] && listo=1 && break; sleep 2; done
[ -n "${listo:-}" ] || { echo "::error::Android no arranca"; tail -30 /tmp/emulador.txt; exit 1; }
adb root > /dev/null; timeout 60 adb wait-for-device
adb shell settings put global window_animation_scale 0; adb shell input keyevent 82
adb shell dumpsys package com.android.chrome | grep -m1 versionName; adb shell wm size; adb shell wm density
