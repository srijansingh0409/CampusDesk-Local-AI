"""Download the public PDF and optional GGUF model once; no network during QA."""
from pathlib import Path
import argparse, hashlib, urllib.request
from assistant import PDF, PDF_URL, MODEL, MODEL_URL
def pull(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        print(f"Already present: {path} ({path.stat().st_size:,} bytes)");return
    temp=path.with_suffix(".part")
    print(f"Downloading {url} ...",flush=True)
    try:
        with urllib.request.urlopen(url,timeout=60) as r, temp.open("wb") as f:
            while chunk:=r.read(1024*1024):f.write(chunk)
        temp.replace(path)
    finally:
        if temp.exists():temp.unlink()
    print(f"Saved {path} ({path.stat().st_size:,} bytes)")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--model",action="store_true");args=p.parse_args()
    pull(PDF_URL,PDF)
    if args.model:pull(MODEL_URL,MODEL)
