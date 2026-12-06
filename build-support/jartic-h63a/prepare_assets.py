from pathlib import Path
import zipfile,sys,hashlib
root=Path(sys.argv[1]); archive=Path(sys.argv[2]); dest=root/'android/app/src/main/assets/jartic';dest.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(archive) as z:
    data=z.read('regulation.pmtiles')
assert len(data)==13155466 and data[:7]==b'PMTiles'
(dest/'regulation.pmtiles').write_bytes(data)
print(hashlib.sha256(data).hexdigest())
