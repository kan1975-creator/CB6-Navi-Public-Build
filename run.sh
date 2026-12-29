set -euo pipefail
adb root
adb wait-for-device
test "$(adb shell id -u | tr -d '\r')" = 0
stable=0; previous=""
for i in $(seq 1 90); do
 current=$(adb shell pidof system_server | tr -d '\r' || true)
 if [ -n "$current" ] && adb shell service check package | grep -q 'found' && adb shell pm path android | grep -q '^package:'; then
  if [ "$current" = "$previous" ]; then stable=$((stable+1)); else stable=1; fi
  previous="$current"; if [ "$stable" -ge 6 ]; then break; fi
 else stable=0; previous=""; fi
 sleep 5
done
test "$stable" -ge 6
adb install --no-streaming -g existing.apk > evidence/install-result.txt 2>&1
adb shell getprop ro.product.cpu.abilist > evidence/install-abi.txt
adb shell monkey -p jp.cb6.navi -c android.intent.category.LAUNCHER 1 >/dev/null
pid=""
for i in $(seq 1 60); do
 pid=$(adb shell pidof jp.cb6.navi | tr -d '\r' | awk '{print $1}' || true)
 if [[ "$pid" =~ ^[0-9]+$ ]]; then break; fi
 sleep 2
done
[[ "$pid" =~ ^[0-9]+$ ]]
adb push frida-server /data/local/tmp/cb6-frida-server >/dev/null
adb shell chmod 755 /data/local/tmp/cb6-frida-server
adb shell 'nohup /data/local/tmp/cb6-frida-server >/data/local/tmp/cb6-frida.log 2>&1 </dev/null &'
sleep 3
trap 'rc=$?; echo "$rc" > evidence/diagnostic-exit.txt; exit "$rc"' EXIT
timeout 840 hook-env/bin/python -u measure.py "$pid" | tee evidence/progress.txt
