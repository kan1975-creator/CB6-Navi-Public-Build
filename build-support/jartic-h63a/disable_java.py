from pathlib import Path
import re,sys
p=Path(sys.argv[1])/'android/app/src/main/java/app/organicmaps/cb6/signals/SignalController.java'
s=p.read_text()
for name in ('start','requestIfNeeded','publish'):
 pattern=r'\bvoid\s+'+name+r'\s*\([^)]*\)\s*\{'
 m=list(re.finditer(pattern,s))
 if len(m)!=1: raise RuntimeError('legacy method anchor '+name)
 a=m[0].end(); b=a; depth=1
 while depth:
  c=s[b]; depth+=(c=='{')-(c=='}'); b+=1
 s=s[:a]+'\n    // JARTIC replaces legacy signal acquisition.\n  '+s[b-1:]
p.write_text(s)
