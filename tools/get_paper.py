"""Retrieve the unchanged author version for a personal course copy."""
import hashlib
import pathlib
import urllib.request

path=pathlib.Path(__file__).resolve().parents[1]/"paper"/"OriginalPaper.pdf"
source="https://arxiv.org/pdf/2308.03672v1"
digest="09adefe3c23205a84fa7e800ba3db48be08b2bcbd6eed936ff8e6d1857b7aa3d"
if path.exists():
    data=path.read_bytes()
else:
    with urllib.request.urlopen(source,timeout=60) as response:
        data=response.read()
if not data.startswith(b"%PDF") or hashlib.sha256(data).hexdigest()!=digest:
    raise SystemExit("Unexpected file. Check the source manually: "+source)
if not path.exists():
    with path.open("xb") as output: output.write(data)
print("Verified:",path)
