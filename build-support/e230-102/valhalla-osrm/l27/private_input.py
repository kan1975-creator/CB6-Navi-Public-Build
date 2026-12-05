"""Retrieve a pinned input from the folder already authorized for road DB access."""
import hashlib
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from download import FOLDER, list_files, fetch, API

name, digest, destination = sys.argv[1:]
folders = list_files(f"name = '{FOLDER}' and mimeType = 'application/vnd.google-apps.folder'")
if len(folders)!=1:
    raise SystemExit('Original folder unavailable or ambiguous')
items=list_files("'" + folders[0]['id'] + "' in parents")
matches=[f for f in items if f['name']==name]
if len(matches)!=1:
    raise SystemExit('Required private file unavailable or ambiguous: '+name)
p=Path(destination)
fetch(API+'/'+matches[0]['id']+'?alt=media&supportsAllDrives=true',p)
with p.open('rb') as file:
    if hashlib.file_digest(file,'sha256').hexdigest()!=digest:
        raise SystemExit('Original digest mismatch: '+name)
