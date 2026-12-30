#!/usr/bin/env python3
from pathlib import Path
import argparse,shutil,json,re
from event_loop import init_project
ap=argparse.ArgumentParser(); ap.add_argument('destination'); ap.add_argument('--book-json',required=True); a=ap.parse_args(); dest=Path(a.destination); dest.mkdir(parents=True,exist_ok=True); src=Path(a.book_json); shutil.copy2(src,dest/'book.json'); data=json.loads(src.read_text(encoding='utf-8')); title=data.get('metadata',{}).get('title','ebook-project'); pid=re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-') or 'ebook-project'; init_project(dest,pid); print(dest)
