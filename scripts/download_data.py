"""Download the official dataset and unpack it into data/raw/."""
import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip"
RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request) as response:
        zipfile.ZipFile(io.BytesIO(response.read())).extractall(RAW)
    print("Files in data/raw:", sorted(p.name for p in RAW.iterdir()))
