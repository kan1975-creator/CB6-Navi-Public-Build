import hashlib,json,shutil,sys,subprocess
from pathlib import Path
root=Path(sys.argv[1]); here=Path(__file__).resolve().parent
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()=="7113ccb5f086183f8884b2aa4e58c987466b6704"
assert not subprocess.check_output(["git","-C",str(root),"status","--porcelain","--untracked-files=no"],text=True).strip()
for n,h in json.loads((here/"manifest.json").read_text()).items():
    src=here/"overlay"/n
    assert hashlib.sha256(src.read_bytes()).hexdigest()==h,n
    shutil.copyfile(src,root/n)
with (root/"libs/routing/CMakeLists.txt").open("a") as f:
    f.write("\nadd_executable(cb6_r2s_integration "+str(here/"integration.cpp")+")\ntarget_link_libraries(cb6_r2s_integration PRIVATE routing)\n")
