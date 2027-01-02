#!/usr/bin/env bash
# Arranca un Android entero (Chrome de verdad, 412 px de ancho, como el móvil del usuario) en la máquina de GitHub. Mensaje 724.
set -euo pipefail
IMAGEN="system-images;android-35;google_apis;x86_64"
trap 'c=$?; [ $c = 0 ] || { echo "::error::Android no arranca (código $c)"; tail -40 /tmp/emulador.txt /tmp/sdk.txt 2> /dev/null; df -h / /mnt 2> /dev/null; ls -l /dev/kvm; }' EXIT
export ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"      # sin esto, avdmanager lo crea en una carpeta y el emulador lo busca en otra
SDK="${ANDROID_HOME:?}"; PATH="$SDK/cmdline-tools/latest/bin:$SDK/platform-tools:$SDK/emulator:$PATH"
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm4all.rules > /dev/null
sudo udevadm control --reload-rules; sudo udevadm trigger --name-match=kvm
sdkmanager "emulator" "platform-tools" "$IMAGEN" > /tmp/sdk.txt 2>&1
avdmanager create avd -n movil -k "$IMAGEN" -d pixel_7 --force <<< no >> /tmp/sdk.txt 2>&1
emulator -list-avds; emulator -accel-check || true
nohup emulator -avd movil -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -cores 4 -memory 6144 > /tmp/emulador.txt 2>&1 &
timeout 180 adb wait-for-device
for _ in $(seq 120); do [ "$(adb shell getprop sys.boot_completed 2> /dev/null | tr -d '\r')" = 1 ] && listo=1 && break; sleep 2; done
[ -n "${listo:-}" ]
sleep 15; timeout 60 adb wait-for-device      # recién encendido corta una vez la conexión
adb shell settings put global window_animation_scale 0; adb shell input keyevent 82
adb shell pm grant com.android.chrome android.permission.POST_NOTIFICATIONS      # si no, Chrome tapa media pantalla con su pregunta
# sin tarjeta gráfica, dibujar 1080 × 2400 puntos ahogaba la máquina y hasta una página sin código se quedaba en blanco: 720 × 1600, con los mismos 412 px de ancho para la web
adb shell wm size 720x1600; adb shell wm density 280
adb shell dumpsys package com.android.chrome | grep versionName; adb shell wm size; adb shell wm density
