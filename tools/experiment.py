"""Run from the project root. Only Python standard library required."""
import argparse
import csv
import io
import os
from pathlib import Path
import platform
import statistics as stats
import subprocess
import sys
import hashlib

def save(path, rows):
    with path.open("w",encoding="ascii",newline="") as f:
        csv.writer(f,lineterminator="\n").writerows(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--exe",type=Path,default=Path("bin/mt.exe" if os.name=="nt" else "build/mt"))
    ap.add_argument("--out",type=Path,default=Path("rerun"))
    ap.add_argument("--repeats",type=int,default=7)
    args=ap.parse_args()
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    binary=args.exe.resolve()
    def run(*cmd):
        return subprocess.check_output([str(binary),*cmd],text=True,encoding="ascii")
    digest=hashlib.sha256(binary.read_bytes()).hexdigest()
    (out/"run.txt").write_text(
        f"Platform: {platform.platform()}\nPython: {sys.version}\nBinary SHA256: {digest}\n"
        f"1 warm-up plus {args.repeats} paired runs. Alternating order. All times in ms.\n"
        "Peak: 3 fresh process runs per case and method. 0 if unavailable.\n",encoding="utf8")
    raw=run("bench",str(args.repeats))
    (out/"timings.csv").write_bytes(raw.encode("ascii"))
    groups={}
    for row in csv.DictReader(io.StringIO(raw)):
        groups.setdefault(row["case"],[]).append(row)
    mem=[["case","method","rep","distance","peak_KiB"]]
    summary=[["case","n","m","A1","A2","distance","ref_cells","new_cells",
              "ref_ms","new_ms","speedup","ref_min","ref_max","new_min","new_max",
              "ref_peak_KiB","new_peak_KiB"]]
    for tag,rows in groups.items():
        assert len(rows)==args.repeats and len({r["distance"] for r in rows})==1
        r=rows[0]
        peak=[]
        for method in ("ref","fast"):
            peaks=[]
            for i in range(1,4):
                name,kind,distance,value=run("profile",tag,method).strip().split(",")
                assert name==tag and kind==method and distance==r["distance"]
                peaks.append(int(value))
                mem.append([tag,method,i,distance,value])
            peak.append(stats.median(peaks))
        a=[float(t["ref_ms"]) for t in rows]
        b=[float(t["new_ms"]) for t in rows]
        x,y=stats.median(a),stats.median(b)
        summary.append([r[k] for k in summary[0][:8]]+[x,y,round(x/y,4),min(a),max(a),min(b),max(b)]+peak)
        print(tag,x,y,round(x/y,2),peak,flush=True)
    save(out/"memory.csv",mem)
    save(out/"summary.csv",summary)
if __name__=="__main__": main()
