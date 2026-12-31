"""Assemble a personal submission ZIP after adding the actual team details.
Only listed project artifacts and the verified original paper are included.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
import argparse
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
ap.add_argument("destination",type=Path,nargs="?",default=Path("CS240-submission.zip"))
target=ap.parse_args().destination.resolve()
if target.suffix.lower()!=".zip":
    raise SystemExit("Expected a .zip destination.")
subprocess.run([sys.executable,str(root/"tools/get_paper.py")],check=True)
files=["README.md","CMakeLists.txt","bin/mt.exe","bin/check.exe","bin/ablation.exe",
       "paper/OriginalPaper.pdf","paper/README.md","report/Report.pdf",
       "report/Report.tex","report/measurements.tex","report/team.json","report/build_report.py",
       "report/pathFigure.pdf","report/depthFigure.pdf",
       "data/README.md","results/run.txt","results/verification.txt","tools/requirements.txt"]
for glob in ["src/*.hpp","src/*.cpp","tests/*.cpp","tools/*.py","examples/*.tree",
             "examples/midpoint.csv","data/*.tree","results/*.csv"]:
    files.extend(sorted(p.relative_to(root).as_posix() for p in root.glob(glob)))
assert len(files)==len(set(files))
for name in files:
    if not (root/name).is_file(): raise SystemExit("Missing file: "+name)
target.parent.mkdir(parents=True,exist_ok=True)
with ZipFile(target,"x",ZIP_DEFLATED,compresslevel=9) as package:
    for f in sorted(files): package.write(root/f,"CS240/"+f)
with ZipFile(target) as package:
    assert package.testzip() is None
print(len(files),"files:",target)
print("SHA256:",sha256(target.read_bytes()).hexdigest())
