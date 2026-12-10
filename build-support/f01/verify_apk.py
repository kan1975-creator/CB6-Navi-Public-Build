import glob,zipfile
files=glob.glob('comaps/android/app/build/outputs/apk/web/release/*.apk'); assert len(files)==1,files
with zipfile.ZipFile(files[0]) as z:
 bad=[n for n in z.namelist() if n.rsplit('/',1)[-1].startswith('cb6_r3l_')]; assert not bad,bad
print('PASS: R3L assets absent')
