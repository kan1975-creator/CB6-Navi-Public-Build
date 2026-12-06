from pathlib import Path
import sys,re
root=Path(sys.argv[1])
renderer=root/'libs/map/cb6_signal_renderer.inc'
assert renderer.is_file()
renderer.write_text('''// JARTIC is the sole active signal renderer.
void Framework::SetCb6Signals(Cb6SignalSnapshot) {}
void Framework::UpdateCb6Signals(ScreenBase const &) {}
''')
jni=root/'android/sdk/src/main/cpp/app/organicmaps/sdk/cb6_signal_jni.inc'
s=jni.read_text()
assert 'Java_app_organicmaps_sdk_Framework_nativeSetCb6Signals' in s
# Preserve the ABI while eliminating all old snapshot ingestion.
start=s.index('JNIEXPORT void JNICALL Java_app_organicmaps_sdk_Framework_nativeSetCb6Signals')
brace=s.index('{',start)
depth=1; end=brace+1
while depth:
 c=s[end];depth+=(c=='{')-(c=='}');end+=1
jni.write_text(s[:brace]+'{}'+s[end:])
assets=root/'android/app/src/main/assets'
for name in ['cb6_signal_members.bin','hokkaido_signals_v2.sqlite','cb6_signals_manifest.json','cb6_signals_manifest.sig']:
 p=assets/name
 if p.exists():p.unlink()
gradle=root/'android/app/build.gradle'
s=gradle.read_text()
pattern=r'(?m)^(\s*noCompress\s*=\s*\[)([^\n\]]*)(\])'
matches=list(re.finditer(pattern,s))
assert len(matches)==1, 'Expected one final noCompress assignment'
m=matches[0]
s=s[:m.start()]+m.group(1)+m.group(2)+", 'pmtiles'"+m.group(3)+s[m.end():]
gradle.write_text(s)
print('PMTiles added to existing noCompress assignment')
print('Legacy native signal renderer disabled; Java producer removal still required.')
