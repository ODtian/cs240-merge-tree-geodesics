"""Rebuild the English report from results/*.csv and report/team.json.
Run from the repository root with Python 3.10+ and ReportLab 5.1.
"""
from pathlib import Path
from html import escape
import csv, json, math, os, statistics
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as metrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
FONTDIR=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
fallback=Path("/usr/share/fonts/truetype/liberation2")
for alias,windows,linux in [
    ("Body","times","Serif-Regular"),("Bold","timesbd","Serif-Bold"),
    ("Italic","timesi","Serif-Italic"),("BI","timesbi","Serif-BoldItalic"),
    ("UI","calibri","Sans-Regular"),("Strong","calibrib","Sans-Bold"),
    ("Code","consola","Mono-Regular")]:
    file=FONTDIR/(windows+".ttf")
    if not file.exists():file=fallback/("Liberation"+linux+".ttf")
    metrics.registerFont(TTFont(alias,str(file)))
metrics.registerFontFamily("Body",normal="Body",bold="Bold",italic="Italic",boldItalic="BI")
metrics.registerFontFamily("UI",normal="UI",bold="Strong",italic="UI",boldItalic="Strong")
W,H=A4
X=51;D=W-2*X; R=W-X
ink="#17273B";teal="#006C67";sub="#465B70";blue="#315579";orange="#AD4D23"
grid="#CDD8DE";light="#F0F5F7";soft="#E2F3F0"
team=json.loads(Path("report/team.json").read_text(encoding="utf8"))
rows=list(csv.DictReader(open("results/summary.csv",encoding="ascii")))
raw=list(csv.DictReader(open("results/timings.csv",encoding="ascii")))
memory=list(csv.DictReader(open("results/memory.csv",encoding="ascii")))
by={r["case"]:r for r in rows}
assert len(rows)==22 and len(raw)==154 and len(memory)==132
for r in rows:
    t=[v for v in raw if v["case"]==r["case"]]
    assert len(t)==7 and all(v["distance"]==r["distance"] for v in t)
    for field in ["ref_ms","new_ms"]:
        assert statistics.median(float(v[field]) for v in t)==float(r[field])
    for method,key in [("ref","ref_peak_KiB"),("fast","new_peak_KiB")]:
        u=[v for v in memory if v["case"]==r["case"] and v["method"]==method]
        assert len(u)==3 and statistics.median(int(v["peak_KiB"]) for v in u)==int(r[key])
assert "71824" in Path("results/verification.txt").read_text()
c=canvas.Canvas("report/Report.pdf",pagesize=A4,invariant=True,pageCompression=1)
c.setTitle("Exact merge-tree geodesics with a two-index dynamic program")
c.setAuthor(team["authors"] or "CS240 project")
c.setSubject("Algorithm design, analysis and reproducible experiments")
def color(x):return HexColor(x)
def put(x,top,s,f="UI",size=10,col=ink,align="left"):
    c.setFont(f,size);c.setFillColor(color(col))
    {"left":c.drawString,"center":c.drawCentredString,"right":c.drawRightString}[align](x,H-top,str(s))
def line(x,y,u,v,col=grid,width=0.65):
    c.setStrokeColor(color(col));c.setLineWidth(width);c.line(x,H-y,u,H-v)
def rect(x,y,w,h,col):
    c.setFillColor(color(col));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def circle(x,y,r,col):
    c.setFillColor(color(col));c.circle(x,H-y,r,stroke=0,fill=1)
def textat(x,top,w,s,sz=11,lead=14.6,font="Body",col=ink):
    style=ParagraphStyle("p",fontName=font,fontSize=sz,leading=lead,textColor=color(col),spaceAfter=0)
    para=Paragraph(s,style)
    _,h=para.wrap(w,900)
    para.drawOn(c,x,H-top-h)
    return h
def p(s,gap=8,sz=11,lead=14.6,font="Body",col=ink):
    global y
    y+=textat(X,y,D,s,sz,lead,font,col)+gap
def sect(s):
    global y
    y+=4;put(X,y+12,s,"Strong",13.5,teal);y+=21
def title(s):
    global y
    put(X,y+21,s,"Bold",23);y+=34
def caption(s):
    p(s,10,9.2,11.7,"UI",sub)
def eq(s):
    global y
    assert metrics.stringWidth(s,"Italic",12.2)<D-8,s
    put(W/2,y+13,s,"Italic",12.2,ink,"center");y+=24
def algorithm(label,code):
    global y
    lines=code.strip("\n").splitlines()
    h=34+len(lines)*12.45
    rect(X,y,D,h,light);rect(X,y,2.1,h,teal)
    put(X+10,y+14,label,"Strong",10.3,teal)
    for i,s in enumerate(lines):
        assert metrics.stringWidth(s,"Code",9.35)<D-39,s
        put(X+24,y+30+i*12.45,i+1,"UI",8.0,sub,"right")
        put(X+33,y+30+i*12.45,s,"Code",9.35)
    y+=h+10
def table(head,values,widths,ht=19,sz=9.5):
    global y
    widths=[D*w/sum(widths) for w in widths]
    for i,row in enumerate([head]+values):
        if i==0:rect(X,y,D,ht,ink)
        elif i%2==1:rect(X,y,D,ht,light)
        off=X
        for j,(s,w) in enumerate(zip(row,widths)):
            f="Strong" if not i or j==len(row)-1 else "UI"
            col="#FFFFFF" if not i else (teal if j==len(row)-1 else ink)
            assert metrics.stringWidth(str(s),f,sz)<=w-7,(s,w)
            put(off+5 if j==0 else off+w-5,y+ht/2+sz*.32,s,f,sz,col,"left" if j==0 else "right")
            off+=w
        y+=ht
    line(X,y,R,y);y+=8
def start(page,s):
    global y,num
    num=page
    c.bookmarkPage(f"p{page}");c.addOutlineEntry(s,f"p{page}",level=0)
    put(X,33,"CS240    /    ALGORITHM DESIGN AND ANALYSIS","Strong",9.3,teal)
    put(R,33,s.upper(),"UI",9.3,sub,"right")
    line(X,42,R,42,grid);y=55
def finish():
    print(f"Page {num}: end at {y:.1f} pt")
    if y>793:print("OVERFLOW")
    line(X,797,R,797)
    put(X,814,"Exact merge-tree geodesics    /    Experimental report","UI",9,sub)
    put(R,814,f"{num:02d}   /   08","Strong",9.5,teal,"right")
    c.showPage()
def fnum(r,k,d=2):return f'{float(r[k]):,.{d}f}'
def ratio(r):return fnum(r,"speedup",1)+"×"
def mib(r,f):return f'{int(r[f+"_peak_KiB"])/1024:.1f}'
def span(rs):
    a=[float(r["speedup"]) for r in rs]
    return f"{min(a):.1f}× to {max(a):.1f}×"
def diagram():
    global y
    for j,t in enumerate([0,.5,1]):
        x=X+(j+.5)*D/3
        put(x,y+11,["Input A","Midpoint","Input B"][j],"Strong",10,sub,"center")
        def pos(h):return y+121-6.95*h
        fork=5+t;peak=11+2*t;low=.4*fork
        line(x,pos(0),x,pos(fork),teal,2)
        line(x,pos(fork),x-27,pos(peak),blue,2)
        line(x,pos(fork),x+30,pos(8),blue,2)
        if t<1:
            line(x,pos(low),x-36,pos(low+1-t),orange,1.7)
            circle(x-36,pos(low+1-t),2.6,orange)
            circle(x,pos(low),2.6,teal)
            put(x-40,pos(low+1-t)+3,f"{1-t:g}","Strong",9.2,orange,"right")
        for xx,hh,v in [(x,0,teal),(x,fork,teal),(x-27,peak,blue),(x+30,8,blue)]:
            circle(xx,pos(hh),2.9,v)
        put(x-32,pos(peak)+3,f"{peak:g}","UI",9.4,ink,"right")
        put(x+35,pos(8)+3,"8","UI",9.4)
        put(x+6,pos(fork)+4,f"{fork:g}","UI",9.4)
        put(x+6,pos(0)+3,"0","UI",9.4)
    y+=133

start(1,"Introduction")
put(X,80,"Exact merge-tree geodesics with a","Bold",26.5)
put(X,110,"two-index dynamic program","Bold",26.5)
y=124
p(escape(team["authors"] or "CS240 course project   /   Experimental study"),7,10.5,13,"UI",sub)
line(X,y,R,y,teal,1.1);y+=10
p("<b>Abstract.</b> Finding a shortest deformation between two merge trees requires an optimal matching of downward paths. The reference algorithm indexes a state by four vertices. We replace it with a dynamic program on pairs of matched nodes and evaluate potential path endpoints in batches. For two N-node trees, the worst-case bounds fall from quartic time and space to cubic time and quadratic space, without changing the absolute-length cost. On 71,824 ordered small-tree pairs, both implementations agree with direct enumeration. The batched solver takes "+fnum(by["comb-96"],"new_ms")+" ms rather than "+fnum(by["comb-96"],"ref_ms")+" ms on a pair of 192-node combs. Across ten flow and terrain comparisons it is "+span(rows[12:])+" faster. These timings include a recovered mapping and one interpolated tree, not extraction from the original grid.",9,10.9,14.3)
p("<b>Keywords</b>   Merge trees; dynamic programming; path mapping; scientific visualization",9,9.6,12,"UI",teal)
sect("1    Introduction")
p("A scalar field can contain several peaks that become connected as a threshold falls. A merge tree records the order of those connections and the scalar differences between them. When a simulation is sampled at two times, what is a least-cost way to transform one such hierarchy into the other?")
p("Wetzels et al. [1] construct a geodesic from a single optimal path mapping. The path solver itself comes from Wetzels and Garth [2]. Enumerating two paths is expensive even on binary trees. This report asks whether their endpoints can be selected exactly without storing a state for every pair of paths.")
diagram()
caption("<b>Figure 1.</b> The included demo. Dark labels give heights above the root; orange labels give the length of a disappearing side branch. The two main peaks remain matched. The optimal cost is 4 and the midpoint is at distance 2 from each input. Horizontal positions are for layout only.")
p("<b>Reading the example.</b> One path in A passes through the lower fork and reaches height 5. It matches the single stem of length 6 in B. Its two outgoing paths have lengths 6 and 3, paired with 7 and 2. Three length changes of one unit plus deletion of the orange branch cost four. Forcing the lower forks to match directly would miss this solution.")
sect("1.1    Scope and contribution")
p("We implement the pairwise problem, not the multi-tree barycenter iteration. We retain the paper’s cost and interpolation rule. Our change is to settle an incoming path before entering a state, then batch all possible settlements by a monotone scan. We compare with a compact four-index implementation and test whether savings persist on measured terrain and simulated flow data.")
finish()

start(2,"Methods   /   Reference model")
title("2    Methods")
sect("2.1    Input, feasible mappings and objective")
p("Let A and B be unordered rooted trees with n and m vertices. The root has one child. Every other internal node has at least two. Each edge has positive length. Write C(p) for the children of p, T[u] for the subtree including u, and d(x) for the sum of edge lengths from the root to x. The path p to x has length L(p,x) = d(x) − d(p), where p is a strict ancestor of x.")
p("Following Definition 2 of [1], a mapping consists of pairs of nonempty downward paths. Distinct paths on either side cannot share an edge. Each new pair must start at the two roots or at the corresponding ends of an earlier pair. Pairing paths of lengths a and b costs |a − b|. Every unused edge is charged its full length. The desired output is a minimum-cost mapping, its distance and a tree at a chosen interpolation time.")
sect("2.2    Four-index reference solver")
p("In state R(p,x,q,y), the incoming paths p to x and q to y are still open. They may be closed together, or one may be extended while discarding the other branches on that side. Let B(x) denote the total length strictly below x, and M(u) the length of the edge into u plus B(u). The tree is implicit in the vertex name. MATCH maximizes a sum of weights over a partial one-to-one matching of two child sets.")
algorithm("Algorithm 1    Reference path recurrence [2], with compact storage", """
for x, y in child-before-parent order on both trees:
  g(u,v) = M(u) + M(v) - R(x,u,y,v)  for children u,v of x,y
  for each strict ancestor p of x and q of y:
    best = infinity
    if both endpoints are leaves or both are internal:
      best = |L(p,x)-L(q,y)| + B(x) + B(y) - MATCH(C(x),C(y),g)
    for u in C(x): best = min(best, R(p,u,q,y) + B(x) - M(u))
    for v in C(y): best = min(best, R(p,x,q,v) + B(y) - M(v))
    R(p,x,q,y) = best
return R(rootA, childA, rootB, childB) and trace minimizing moves
""")
p("<b>Why the cases suffice.</b> A path passing through x without ending there can continue through only one child. A matched side branch would need a previous path ending at x and thus reuse the incoming edge. The same reasoning applies at y. If both paths end, their children can be matched independently. When only one endpoint is a leaf, extending the opposite path to a leaf never increases cost (Section 2.4). The leaf-leaf case has no child cost. Induction over descendant subtrees proves the recurrence.")
sect("2.3    A stronger comparison than padded storage")
p("If x has unweighted depth h, it admits exactly h strict ancestors. Assign a contiguous block of h indices to x, and use the depth of p as its position in that block. This makes each valid pair (p,x) addressable in constant time and eliminates all invalid cells without dropping any candidate path.")
p("The archived solver [3] allocates a rectangular array indexed by nodes and depth limits. Our reference packs only valid ancestor pairs by node offset and ancestor depth. It does not store a full mapping per state. Both solvers use the same assignment routine, integer lengths and certificate checker. No author runtime is reported as our own.")
finish()

start(3,"Methods   /   Proposed algorithm")
title("A state after the incoming paths close")
sect("2.4    Replace cost by an equivalent saving")
p("Let D be the total length of both trees. If every edge were deleted or inserted, the cost would be D. Pairing paths saves a + b − |a − b| = 2 min(a,b). The terms add because paid paths are edge-disjoint. Define F(p,q) as the maximum <i>half-saving</i> below two corresponding nodes, excluding the already closed incoming paths. For children u of p and v of q, define")
eq("W(u,v) = max { F(x,y) + min(L(p,x), L(q,y)) : x in T[u], y in T[v] }.")
eq("F(p,q) = MATCH(C(p), C(q), W),          distance = D − 2 F(rootA,rootB).")
p("Each child has a unique parent, so W needs no extra start indices. F is zero when either child set is empty. Unlike simply dropping two indices from R, this formulation never forgets the length of an open path.")
p("<b>Equivalence.</b> The first edges used below (p,q) induce a partial matching of children. Once endpoints x,y are fixed, no matched branch can leave the interior of either chosen path. All possible future gains lie below (x,y); unpaired branches are already paid for in D. Conversely, joining the chosen paths and their optimal continuations yields a valid mapping: distinct child pairs have disjoint subtrees, and each continuation starts at its paired endpoints. Induction in left-tree postorder proves equality.")
p("<b>Terminal ties.</b> If just one endpoint is a leaf, F there is zero. Extending the other endpoint to any leaf does not decrease the minimum of the two lengths and cannot consume a different chosen path. For an optimal solution the gain therefore stays equal. The program makes this extension when tracing back.")
sect("2.5    Evaluate all starts on one ancestor chain together")
p("Directly evaluating W by a Cartesian product would still take quartic time. For fixed edge (p,u) and fixed right endpoint y, sort x in T[u] by a = L(p,x). Denote F(x,y) by s. At threshold b = L(q,y), the best candidate is the larger of the prefix maximum of s+a for a ≤ b and b plus the suffix maximum of s for a > b.")
eq("max over x of [s + min(a,b)] = max { max over a ≤ b of (s + a),  b + max over a > b of s }.")
algorithm("Algorithm 2    Batched maximum, retaining the maximizing endpoints", """
initialize W to zero; build lists S[u] ordered by root distance
for p in left-tree postorder:
  for u in C(p), y in all non-root right vertices:
    build suffix maxima of F(x,y) in S[u]; clear prefix; i = 0
    for v = y, parent(y), ... excluding the right root:
      q = parent(v); b = L(q,y)
      while i < size(S[u]) and L(p,S[u][i]) <= b:
        x = S[u][i]; prefix.update(F(x,y) + L(p,x), x); i++
      W(u,v).update(max(prefix, b + suffix[i]), endpoints)
  for q in B: F(p,q) = MATCH(C(p), C(q), W)
return D - 2 F(rootA,rootB) and trace maximizing child pairs
""")
caption("Empty maxima are negative infinity. Each update retains the old value if it is at least as large. Suffix entries store the attaining x as well as its score. All F(x,·) rows read by a scan are final because x is strictly below p.")
p("The roots have a single child, so traceback starts with one pair. At each visited state the algorithm recovers the maximizing child assignment. For each selected child pair it emits the stored path endpoints, then processes the corresponding F state. Only endpoint indices, not lists of whole solutions, are stored.")
finish()


start(4,"Methods   /   Analysis")
title("Why the scan reduces total work")
sect("2.6    Scan invariant and complexity")
p("Along the ancestor chain of y, b never decreases. Immediately after the while loop, every element before i has length at most b and every remaining element has length greater than b. The two maxima thus partition all endpoints without loss, including equal lengths. For a fixed v, exactly the descendants y in T[v] reach it, once each. Taking a maximum across those visits computes W(u,v) exactly.")
p("Write A<sub>1</sub> and A<sub>2</sub> for the sums of unweighted node depths. These count strict ancestor pairs. Reference storage has A<sub>1</sub>A<sub>2</sub> entries. For binary trees each takes constant work, so time and space are both proportional to that product. On two combs both depth sums grow quadratically, making the fourth power attainable.")
p("Orient the inputs so n ≤ m. Sort the n left vertices once by weighted root distance. Append each x to the lists of x and all of its non-root ancestors in this order. Every list is now sorted. They contain A<sub>1</sub> entries in total, which is O(nm). No list of all right ancestors is stored.")
p("For fixed (u,y), the pointer crosses each x once at most. The scan costs O(|T[u]| + depth(y)), not their product. Summing the first term repeats the left lists m − 1 times. Summing the second term repeats the right depth sum n − 1 times. This is a bound on the full computation, not just one query.")
table(["Batched operation","Total work","Extra storage"],[
    ["Build ordered lists","O(n log n + A1 + m)","O(A1 + n + m)"],
    ["Suffix construction and moving frontier","O((m − 1) A1)","O(n) reused"],
    ["Right ancestor visits","O((n − 1) A2)","O(nm) values and endpoints"],
    ["Match all child sets, binary case","O(nm)","O(1) per assignment"],
    ["Trace paths and interpolate once, binary","O(n + m)","O(n + m)"]
],[200,125,150],19,9.5)
p("Thus total binary time is O(mA<sub>1</sub> + nA<sub>2</sub>) and space is O(nm). For equal N-node inputs this gives O(N³) worst-case time and O(N²) space. On balanced binary inputs the valid-state reference takes Θ(N² log² N) time and the scan takes O(N² log N).")
p("<b>Higher degrees.</b> Positive weights allow saturating the smaller side. Rectangular Hungarian assignment at a pair of degrees a,b costs O(ab min(a,b)). Summing adds at most O(nm min(n,m)), since the degrees sum to n − 1 and m − 1. This preserves the cubic worst-case bound. Chosen assignments are recomputed on traceback, at most once per visited pair.")
sect("2.7    Recover a geodesic, not just its length")
p("Trace the winning endpoints from the root. For each matched path interpolate its length linearly. Merge the two sorted lists of internal positions as fractions of their own path lengths, coalescing equal fractions. Scale deleted branches by 1 − t and inserted branches by t. Input endpoints are returned directly. No matched edge is processed twice.")
p("Between parameters s and t the resulting correspondence costs at most |t − s| times the optimal endpoint distance [1, supplement A]. On each matched path all subsegments scale in fixed proportions, and side branches vary linearly. At an endpoint, match subdivided paths as a whole. The triangle inequality on the three intervals cut by s and t forces equality: any strict saving would contradict endpoint optimality.")
finish()

start(5,"Methods   /   Experimental design")
title("Experimental protocol")
sect("2.8    Correctness checks independent of the recurrence")
p("We generated every unordered weighted tree with 2 to 7 vertices satisfying the degree rules and every such binary tree with 8 vertices. Each edge has length 1 or 2. Children are generated as multisets to avoid permutations. We tested all ordered pairs, including self-pairs and the reversed order of unequal trees.")
p("A separate oracle constructs mappings literally, starting at the roots. It can stop at any time and charge unused edges. Otherwise it attaches a pair of unused paths to an existing endpoint pair. Requiring increasing left end IDs removes duplicates: parents have smaller IDs and a non-root endpoint has only one incoming edge. The oracle does not call either dynamic program or the assignment routine.")
p("The checker re-prices both returned mappings, checks attachment and edge exclusivity, and verifies the two distances from each proposed midpoint. For these small inputs, a factor of 1,680, twice the least common multiple of 1 through 8, converts midpoint edge lengths to integers. The checker rejects nonintegral scaled lengths, then solves both half-distances with the reference algorithm.")
sect("2.9    Inputs for runtime measurements")
p("<b>Controlled shapes.</b> A root stem leads to a full binary tree with L leaves and N = 2L nodes. Balanced trees split leaves evenly. Combs split off one leaf at a time. Edge weights range from 1 through 31 and are fixed functions of preorder ID, descendant leaf count and input side. We vary size, not the optimization rule. The largest reference cases were selected to fit a bounded memory budget.")
p("<b>Fields.</b> We extracted eight join trees from the speed magnitudes of Cylinder2D [5,6] and four split trees from one California elevation patch [7]. The same extracted trees go to both algorithms. Section 3.3 specifies preprocessing. No synthetic weights are used in the field cases.")
sect("2.10    Running environment and measurement boundary")
table(["Component","Recorded configuration"],[
    ["Operating system","Windows 11 Pro for Workstations, x64, build 26200"],
    ["CPU / memory","Intel Xeon E5-2698B v3, 2.00 GHz; approximately 64 GiB"],
    ["Implementation","C++17, Clang 18.1.2, -O3 -DNDEBUG, static MS runtime"],
    ["Preparation / harness","Python 3.10.8, NumPy 2.1.3; single-threaded solver"],
    ["Clock / memory","steady_clock wall time; Windows PeakWorkingSetSize"]
],[129,354],19.6,9.6)
p("Each case has one discarded warm-up pair followed by seven measured pairs in alternating order. We report the ratio of the two median times. Each timed run includes solver-specific preprocessing, DP, traceback and a midpoint, excluding file I/O, grid extraction and certificate checking. Peak resident memory is the median of three fresh processes per solver and case, including process overhead. No time is inferred from the number of cells.")
sect("2.11    Shared preprocessing")
p("Both datasets use a four-neighbor sublevel sweep, negating elevation for the terrain. Equal-level merges are coalesced. A competing component is retained when its persistence is at least 15 speed ticks or 8 meters, respectively; the oldest survives. A root one unit beyond the maximum sweep level supplies the root stem. This defines the input, not a pruning rule inside either DP.")
finish()

def chart(x,top,w,h,points,name):
    # Log y-axis, uniform tick positions for the listed leaf-count sequence.
    put(x,top+10,name,"Strong",11.3)
    x0=x+32; x1=x+w-14; top+=26
    def yy(ms):return top+(4-math.log10(ms))*h/5
    def xx(i):return x0+(x1-x0)*i/(len(points)-1)
    for k in range(-1,5):
        z=yy(10**k);line(x0,z,x1,z,grid,.45)
        put(x0-6,z+3,["0.1","1","10","100","1k","10k"][k+1],"UI",8.2,sub,"right")
    for i,r in enumerate(points):put(xx(i),top+h+13,r["n"],"UI",8.3,sub,"center")
    for field,col in [("ref_ms",blue),("new_ms",teal)]:
        xy=[(xx(i),yy(float(r[field]))) for i,r in enumerate(points)]
        for (xA,yA),(xB,yB) in zip(xy,xy[1:]):line(xA,yA,xB,yB,col,1.5)
        for u,v in xy:
            if field=="ref_ms":rect(u-2.35,v-2.35,4.7,4.7,col)
            else:circle(u,v,2.6,col)
    put((x0+x1)/2,top+h+27,"Nodes per tree","UI",8.7,sub,"center")
start(6,"Results   /   Controlled inputs")
title("3    Results")
sect("3.1    Exact agreement on small inputs")
p("The 268 generated trees formed 71,824 ordered pairs, including 28,900 binary pairs. Both algorithms agreed with the minimum over 25,202,272 legal mappings, including empty mappings. Both certificates passed on every pair. All 71,824 batched midpoints had exactly half the scaled endpoint distance to each input. Seven deliberately invalid cases were rejected. These finite tests complement, rather than replace, the proof.")
sect("3.2    Depth changes the size of the gain")
put(X,y+9,"Median time (ms, log scale)","UI",9.3,sub)
rect(R-151,y+3,5,5,blue);put(R-142,y+9,"Four-index","UI",9.3)
circle(R-64,y+5.5,2.7,teal);put(R-56,y+9,"Batched","UI",9.3)
y+=18
chart(X,y,D/2-9,118,rows[:6],"Balanced trees")
chart(X+D/2+9,y,D/2-9,118,rows[6:12],"Comb trees")
y+=179
caption("<b>Figure 2.</b> Median wall time versus node count. The horizontal axis doubles on the left and advances by 32 nodes on the right. The vertical scale is identical. Every plotted pair produced equal distances.")
table(["Shape","N","Reference ms","Batched ms","Ratio","Ref MiB","New MiB"],[
    ["Balanced" if i<6 else "Comb",r["n"],fnum(r,"ref_ms",3),fnum(r,"new_ms",3),ratio(r),mib(r,"ref"),mib(r,"new")] for i,r in enumerate(rows[:12])],
    [76,46,91,85,58,65,65],16.9,9.2)
caption("<b>Table 1.</b> Paired timing medians and separate process peak working sets. Ratio = reference median divided by batched median. Small peaks include the resident program and system libraries.")
r=by["comb-96"]
p("At 192 nodes per comb, the reference used 86,694,721 valid scalar cells versus 73,728 in F and W together. The latter count excludes backpointers and ordered lists. The observed peak fell from "+mib(r,"ref")+" to "+mib(r,"new")+" MiB. Its measured time ratio of "+ratio(r)+" is specific to this deep shape; it is not the expected gain on arbitrary trees.")
finish()

start(7,"Results   /   Field data")
title("Do the savings transfer to field data?")
sect("3.3    A numerical flow sequence")
p("The Cylinder2D flow was simulated by Tino Weinkauf using Gerris Flow Solver [5,6]. On the 400 × 50 grid we rounded speed magnitude to thousandths and constructed join trees of low-speed regions. We compared frame 0 with seven fixed times in the 1,001-frame sequence. The offsets include 38 and 75, near a reported half and full period [4]. They are probes, not a blind estimate of the period.")
field=rows[12:19]
terrain=rows[19:]
table(["Frame pair","Nodes","Distance","Ref ms","New ms","Ratio"],[
    [f'0 vs {int(r["case"].split("-")[1])}',r["n"]+" / "+r["m"],r["distance"],fnum(r,"ref_ms",3),fnum(r,"new_ms",3),ratio(r)] for r in field],
    [95,75,80,76,76,71],18.6)
caption("<b>Table 2.</b> Flow results. Distance is in thousandths of the dataset’s speed unit, summed over edits. Times include one reconstructed midpoint.")
p("Among the sampled comparisons, frame 75 is closest to frame 0 (163) and frame 19 is farthest (1,019). This is consistent with a recurring configuration, but says nothing about the identities or locations of individual vortices. The two solvers return identical costs for all seven pairs.")
sect("3.4    Terrain resolution as a quality-control task")
p("We took rows 770–1026 and columns 1310–1566 (zero-based, inclusive) of the 3,601 × 3,601 Mapzen Skadi tile N37W120 [7]. Strides 2, 4 and 8 produce progressively coarser grids over the same footprint. Split trees track how peaks connect as the height threshold decreases. The score is a sum of edits in meters, not a pointwise elevation error.")
table(["Grid vs 257²","Nodes","Distance","Ref ms","New ms","Ratio"],[
    [f'{(256//k)+1} × {(256//k)+1}',r["n"]+" / "+r["m"],f'{int(r["distance"]):,}',fnum(r,"ref_ms",3),fnum(r,"new_ms",3),ratio(r)] for k,r in zip([2,4,8],terrain)],
    [95,75,80,76,76,71],19.5)
caption("<b>Table 3.</b> Terrain results. One high-resolution patch is fixed. Each row changes the grid stride, not the solver’s feasible mappings.")
p("The coarsest grid gives the largest distance, although it is the cheapest to compare. A reviewer could use such a ranking to prioritize terrain patches for inspection. A single patch cannot validate this score as a perceptual quality metric or imply monotonicity for other terrains.")
sect("3.5    Run-to-run variation")
r=by["terrain-2"]
p("For the 129 × 129 comparison, the seven reference times range from "+fnum(r,"ref_min")+" to "+fnum(r,"ref_max")+" ms; the batched times range from "+fnum(r,"new_min")+" to "+fnum(r,"new_max")+" ms. The median peak working set falls from "+mib(r,"ref")+" to "+mib(r,"new")+" MiB. All individual times and memory samples are retained in results/timings.csv and results/memory.csv.")
finish()

start(8,"Discussion   /   References")
title("4    Discussion")
sect("4.1    Interpretation")
p("The state change alone would save storage but still permit quartic endpoint enumeration. The decisive step is that many right-side starts can share a single pass through the left endpoints. The effect grows with depth: for 128 nodes per side the observed gain was "+ratio(by["comb-64"])+" on combs and "+ratio(by["balanced-64"])+" on balanced trees. More scalar cells do not translate into a proportional slowdown; allocation, locality and assignment all matter.")
p("<b>Relation to prior work.</b> The later look-ahead method [4, Section 4.2] moves contraction computations outside the ancestor loops but retains a path term involving both tree depths. We address that term for the original path objective. We neither approximate a more general edit distance nor benchmark a finite look-ahead method as if it had the same feasible set.")
sect("4.2    Limits and next steps")
p("Our proof relies on absolute differences of positive path lengths. It does not transfer unchanged to squared costs, spatial penalties or arbitrary internal-edge contractions [4]. Symmetric trees can have multiple optima, so equal distances need not imply identical interpolants. A tree does not encode horizontal position or absolute elevation. Reconstructing it is not a method for reconstructing a full flow field or terrain surface.")
p("Tests cover one computer, deterministic shape families, one flow simulation and one terrain patch. Each reported case has one pair of inputs, not independent draws. The compact reference is a reimplementation, not a timing of TTK. Future evaluation should vary preprocessing thresholds, test more shapes and isolate the fraction of an application spent extracting trees. An optimized distance calculation cannot remove that cost.")
sect("4.3    Conclusion")
p("Settling path endpoints before recursion preserves the optimum. Batching the endpoint choices reduces the worst-case bounds to cubic time and quadratic space. All measured pairs agreed in cost, with the largest gains on deep trees. This is an algorithmic improvement relative to the stated baseline, not a claim of priority over all tree-matching research.")
sect("Team contributions")
if team.get("members"):
    for member in team["members"]:
        p("<b>"+escape(member["name"])+"</b>   "+escape(member["contribution"]),3,10,12.1)
else:
    p("Names, student IDs and the division of work are pending confirmation by the team.",7,10.4,13.1,"UI",sub)
sect("References")
def ref(k,s,url):
    global y
    put(X,y+8,f"[{k}]","Strong",9.1,teal)
    h=textat(X+19,y,D-19,s+f' <link href="{url}" color="{teal}">[link]</link>',9.55,11.55,"Body",ink)
    y+=h+4.3
ref(1,"F. Wetzels, M. Pont, J. Tierny and C. Garth. Merge Tree Geodesics and Barycenters with Path Mappings. <i>IEEE TVCG</i> 30(1), 1095–1105, 2024. doi:10.1109/TVCG.2023.3326601.","https://doi.org/10.1109/TVCG.2023.3326601")
ref(2,"F. Wetzels and C. Garth. A Deformation-based Edit Distance for Merge Trees. <i>TopoInVis</i>, 29–38, 2022. Algorithm 1. doi:10.1109/TopoInVis57755.2022.00010.","https://arxiv.org/pdf/2208.05850")
ref(3,"SciVisLab and TTK contributors. <i>scivislab/ttk: merge-tree-geodesics</i>. Source archive, Zenodo 8160990, 2023. Release commit d1bc2ff6.","https://zenodo.org/records/8160990")
ref(4,"F. Wetzels, H. Leitte and C. Garth. Accelerating Computation of Stable Merge Tree Edit Distances Using Parameterized Heuristics. <i>IEEE TVCG</i> 31(6), 3706–3718, 2025. doi:10.1109/TVCG.2025.3567120.","https://arxiv.org/pdf/2501.05529")
ref(5,"T. Weinkauf and H. Theisel. Streak Lines as Tangent Curves of a Derived Vector Field. <i>IEEE TVCG</i> 16(6), 1225–1234, 2010. Cylinder2D data, T. Weinkauf.","https://people.kth.se/~weinkauf/notes/cylinder2d.html")
ref(6,"S. Popinet. Free Computational Fluid Dynamics. <i>ClusterWorld</i> 2(6), 2004. Gerris Flow Solver.","https://gerris.dalembert.upmc.fr/")
ref(7,"Mapzen / Tilezen. Terrain Tiles, Skadi elevation tile N37W120. Registry of Open Data on AWS. Sources and attribution: data/README.md.","https://registry.opendata.aws/terrain-tiles/")
finish()
c.save()
