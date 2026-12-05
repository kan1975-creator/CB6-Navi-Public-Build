"""Find the fixed road DB parts with read-only Google Drive credentials."""
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = 'https://www.googleapis.com/drive/v3/files'
FOLDER = 'CB6_B55H56L_4原本道路DB'


def fetch(url, destination=None):
    request = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + os.environ['DRIVE_TOKEN']})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                if destination is None:
                    return json.load(response)
                with destination.open('wb') as output:
                    shutil.copyfileobj(response, output)
                return
        except (OSError, EOFError) as error:
            if isinstance(error, urllib.error.HTTPError) and error.code not in (429, 500, 502, 503, 504):
                raise RuntimeError(f'Drive request rejected (HTTP {error.code})') from None
            if attempt == 3:
                raise RuntimeError('Drive transfer failed after retries') from None
            time.sleep(2 ** attempt)


def list_files(query):
    rows = []
    params = dict(q='trashed = false and ' + query, fields='nextPageToken,files(id,name,size)',
                  pageSize='100', supportsAllDrives='true', includeItemsFromAllDrives='true')
    while True:
        data = fetch(API + '?' + urllib.parse.urlencode(params))
        rows.extend(data['files'])
        if not data.get('nextPageToken'):
            return rows
        params['pageToken'] = data['nextPageToken']


def main(directory):
    names = [f'b55h54b_geometry_4sources.sqlite.zst.{n:02}' for n in range(10)]
    ids = os.getenv('DRIVE_IDS', '').split()
    if not ids:
        folders = list_files(f"name = '{FOLDER}' and mimeType = 'application/vnd.google-apps.folder'")
        if len(folders) != 1:
            raise ValueError('Expected one four-source folder, or supply the ordered part IDs')
        children = list_files("'" + folders[0]['id'] + "' in parents")
        for name in names:
            matches = [f['id'] for f in children if f['name'] == name]
            if len(matches) != 1:
                raise ValueError('Missing or ambiguous Drive part: ' + name)
            ids.append(matches[0])
    if len(ids) != 10 or len(set(ids)) != 10 or not all(re.fullmatch('[A-Za-z0-9_-]+', i) for i in ids):
        raise ValueError('Invalid Drive part list')
    directory.mkdir(parents=True, exist_ok=True)
    for name, ident in zip(names, ids):
        fetch(f'{API}/{ident}?alt=media&supportsAllDrives=true', directory / (name + '.bin'))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
