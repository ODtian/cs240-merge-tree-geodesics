"""Build integer merge-tree fixtures. Raw grids are not redistributed.
Run from the project root. See data/README.md for sources and hashes.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import gzip
import numpy as np

def checked(path, digest):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("unexpected SHA-256: "+str(path))
    return raw

def join(grid, tau):
    """Four-neighbor sublevel sweep with elder-rule prominence filtering.
    Each live component carries a tree tuple (highest merge, lowest value, children).
    Equal-height saddles are collapsed into one multiway event.
    """
    h, w = grid.shape
    a = grid.ravel()
    parent = [-1]*len(a)
    node = {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in np.argsort(a,kind="stable").tolist():
        z = int(a[i])
        adj = []
        if i%w: adj.append(i-1)
        if i%w+1<w: adj.append(i+1)
        if i>=w: adj.append(i-w)
        if i+w<h*w: adj.append(i+w)
        roots = sorted({find(j) for j in adj if parent[j]!=-1})
        children = []
        for r in roots:
            parent[r] = i
            c = node.pop(r)
            if c[0]==z:
                children.extend(c[2])
            else:
                children.append(c)
        parent[i] = i
        if not children:
            node[i] = (z,z,[])
        else:
            children.sort(key=lambda c:c[1])
            keep = [children[0]]+[c for c in children[1:] if z-c[1]>=tau]
            node[i] = keep[0] if len(keep)==1 else (z,keep[0][1],keep)
    assert len(node)==1
    top = next(iter(node.values()))
    rows=[]
    def visit(p,level,t):
        assert level>t[0]
        rows.append((p,level-t[0]))
        index=len(rows)
        for child in t[2]:
            visit(index,t[0],child)
    visit(0,int(a.max())+1,top)
    return rows

def write(out, name, rows):
    path=out/(name+".tree")
    path.write_text(str(1+len(rows))+"\n"+"".join(f"{p} {w}\n" for p,w in rows),
                    encoding="ascii",newline="\n")
    depth=[0];deg=[0]*(len(rows)+1)
    for p,w in rows:
        depth.append(depth[p]+1)
        deg[p]+=1
    print(name,len(depth),sum(depth),max(depth),max(deg))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--flow",type=Path,help="extracted Cylinder2D.am")
    ap.add_argument("--dem",type=Path,help="Mapzen N37W120.hgt.gz")
    ap.add_argument("--out",type=Path,default=Path("data"))
    ap.add_argument("--tau-flow",type=int,default=15)
    ap.add_argument("--tau-dem",type=int,default=8)
    args=ap.parse_args()
    if not (args.flow or args.dem): ap.error("choose --flow, --dem or both")
    args.out.mkdir(parents=True,exist_ok=True)
    print("name nodes sum_depth max_depth max_degree")
    if args.flow:
        raw=checked(args.flow,"8237e11039167d5ec5afc53fd71cb42a7c3d216714351de03645bf001089c734")
        marker=b"# Data section follows\n@1\n"
        start=raw.index(marker)+len(marker)
        vel=np.frombuffer(raw,dtype="<f4",count=1001*50*400*2,offset=start).reshape(1001,50,400,2)
        for t in [0,1,19,38,75,150,225,300]:
            f=vel[t].astype(np.float64)
            speed=np.rint(1000*np.sqrt((f*f).sum(axis=-1))).astype(np.int64)
            write(args.out,f"flow-{t:03d}",join(speed,args.tau_flow))
    if args.dem:
        tile=checked(args.dem,"411a4f04ca8667a7ad5d1cdb61721528c07fbf44da5fe5da495e0a12cc471359")
        elev=np.frombuffer(gzip.decompress(tile),dtype=">i2").reshape(3601,3601)
        # A fixed 257x257 height patch; positive elevations in meters.
        crop=elev[770:1027,1310:1567].astype(np.int64)
        assert crop.min()>0
        for step in [1,2,4,8]:
            write(args.out,f"terrain-{step}",join(-crop[::step,::step],args.tau_dem))
if __name__=="__main__":
    main()
