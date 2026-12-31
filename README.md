# Computing merge tree geodesics in cubic time

CS240 experimental project · C++17 · deterministic, exact path-mapping objective

[Report (PDF)](report/Report.pdf) · [Original paper](paper/README.md) · [Algorithms](src/solvers.hpp) · [Experiment table](results/summary.csv) · [Windows x64 executable](bin/mt.exe)

The project finds an optimal correspondence of downward paths between two positive-edge merge trees and constructs an interpolated tree. It implements the **pairwise** geodesic in [Wetzels et al., TVCG 2024](https://doi.org/10.1109/TVCG.2023.3326601), not the multi-tree barycenter iteration. The four-parameter reference recurrence was introduced in [Wetzels & Garth, TopoInVis 2022](https://arxiv.org/pdf/2208.05850#page=7). All C++ code here is an independent implementation, not a build of TTK.

## Submission map

| Requirement | Location |
|---|---|
| a. Original paper | [Source and DOI](paper/README.md). The local submission ZIP includes the authors’ PDF. After cloning, run `python tools/get_paper.py` to obtain the same file. |
| b. Program source | [Two solvers](src/solvers.hpp), [assignment and verification](src/tree.hpp), [interpolation](src/interpolate.hpp), [CLI](src/main.cpp), [exhaustive oracle](tests/exhaustive.cpp). |
| c. Executable | [mt.exe](bin/mt.exe) for Windows x64; [check.exe](bin/check.exe) verifies small trees. No data or libraries needed for the built-in demonstration. |
| d. Experimental report | [English report](report/Report.pdf) and [LaTeX source](report/Report.tex). Methods: pp. 2–6, results: pp. 7–8, discussion: pp. 8–9. The author byline and actual division of work remain to be supplied. |

## Quick start

In PowerShell, from the project root:

~~~powershell
.\bin\mt.exe demo
.\bin\mt.exe solve examples/A.tree examples/B.tree both 0.5 example-midpoint.csv
.\bin\mt.exe solve data/flow-000.tree data/flow-075.tree both
.\bin\mt.exe solve data/terrain-1.tree data/terrain-4.tree both
.\bin\check.exe
~~~

Expected distances: **4, 4, 163, 1040**. The demo can also be started by double-clicking mt.exe. It compares both solutions, prints the optimal path pairs and checks their costs. For the six-node versus four-node inputs, three matched path pairs contribute 1 each and the unused side edge contributes 1. The [midpoint](examples/midpoint.csv) has six nodes.

### CLI and format

~~~text
mt demo [frame.csv]
mt solve left.tree right.tree [fast|ref|both] [t] [frame.csv]
mt bench [repetitions]
mt profile CASE fast|ref
~~~

- A tree text file starts with N, followed by N−1 lines: **parent_id incoming_length** for vertices 1 through N−1. Root 0 is implicit. Require 0 ≤ parent_id < vertex_id. The root has exactly one child; an internal non-root has at least two. Positive integer lengths total at most 10⁹ per tree. Scale fixed-point samples consistently before supplying them. The optimization is exact for the supplied integers.
- The interpolation parameter t defaults to 0.5, with 0 and 1 returning the input endpoints. The output CSV is a visualization/export format containing node, parent and floating-point edge length. It is not the integer input format. Correspondences use original input IDs. Equal-cost solutions may return different optimal paths.
- The default mode is fast. Both checks and prints the cost of the two solvers and exports the batched solution. The code rejects reference tables above 150 million scalar cells or batched inputs above 25 million node pairs. These allocation guards fail explicitly; no path is pruned.
- Real-data fixtures and provenance: [data/README.md](data/README.md). Synthetic case names encode **leaves** (e.g., comb-96 has 192 vertices). Case names are in [summary.csv](results/summary.csv). Profile reports process peak working set in KiB on Windows, 0 if unavailable. Run field cases and benchmarks from this directory.

## Algorithmic change

The reference stores two still-open paths. The batched method closes both paths first and keeps only their paired endpoints. Relative to deleting/inserting every edge, pairing lengths a and b saves twice their minimum. A node-pair DP assigns first children; a monotone prefix/suffix scan evaluates all right-side ancestors of an endpoint together. Merely reducing the table dimensionality would not reduce the time bound.

| Equal-size inputs, N nodes | Four-index, packed valid states | Batched |
|---|---:|---:|
| Worst-case time (binary) | Θ(N⁴) | O(N³) |
| Worst-case space | Θ(N⁴) | O(N²) |
| Balanced binary time | Θ(N² log² N) | O(N² log N) |

Binary child assignments use the two possible pairings. Higher degrees use exact rectangular Hungarian assignment. Both solvers return certificates. The new method changes neither the path cost nor the allowed path overlaps. The scope does not include arbitrary edge contraction, squared costs, geometric penalties or reconstruction of the original scalar field.

## Results and reproduction

The [checker](results/verification.txt) enumerates 25,202,272 legal mappings on 71,824 ordered tree pairs and independently checks the distances to the midpoint. The experiment compares solver-specific preparation, optimization, traceback and one midpoint, excluding input extraction, disk I/O and certificate checking. See [paired times](results/timings.csv), [peak working sets](results/memory.csv) and [medians](results/summary.csv). On the recorded machine, median-time ratios ranged from **19.1× to 29.0×** across ten field comparisons. The largest comb is a stress case, not a prediction for real trees.

~~~powershell
python tools/experiment.py --exe bin/mt.exe --out rerun --repeats 7
.\bin\ablation.exe | Set-Content -Encoding ascii rerun/ablation.csv
~~~

This uses only the Python standard library. Allow several minutes and about 1 GiB free RAM. Recorded runs: Windows 11 Pro for Workstations, build 26200 (Python may display NT 10.0), Xeon E5-2698B v3, 64 GiB, single-threaded Clang 18.1.2 binaries. One warm-up pair, seven alternating pairs; the ratio divides the two medians. Memory uses three additional fresh processes per solver. Do not expect identical timing on other machines.

### Isolating the effect of the sweep

[The separate three-method experiment](tests/ablation.cpp) checks whether a two-index table alone accounts for the measured time reduction. Method 0 is the packed reference, 1 evaluates each endpoint pair directly, and 2 uses the sweep. Methods 1 and 2 store the same tables and return full mappings. Each input has twelve timed repetitions after warm-up, with every order used twice. At 128 vertices per tree, the number of single leaves separated before the remaining subtree is balanced varies from 0 to 62. The smaller balanced inputs measure overhead. Each CSV timing is the mean of the indicated number of calls. See [raw ablation measurements](results/ablation.csv), Figure 2, and Equation (9). The three-solver and two-solver timings are independent runs; their medians need not coincide.

### Rebuild

CMake 3.16+ and a C++17 compiler suffice for the solver and tests:

~~~console
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
~~~

CMake creates mt, check_mt and ablation, typically under build/Release on Windows or build on Linux. For the exact compiler flags used to produce the submitted Windows programs:

~~~powershell
clang++ -std=c++17 -Wall -Wextra -O3 -DNDEBUG -fms-runtime-lib=static src/main.cpp -o bin/mt.exe -lpsapi
clang++ -std=c++17 -O3 -Wall -Wextra -DNDEBUG -fms-runtime-lib=static tests/exhaustive.cpp -o bin/check.exe
clang++ -std=c++17 -Wall -Wextra -O3 -DNDEBUG -fms-runtime-lib=static tests/ablation.cpp -o bin/ablation.exe
~~~

### Edit the report and add the team

The manuscript uses the LaTeX `article` class. Compile [Report.tex](report/Report.tex) from the report directory using Tectonic or two passes of pdfLaTeX. To use Overleaf, upload Report.tex, measurements.tex, pathFigure.pdf and depthFigure.pdf together and select Report.tex as the main file. No Python is required for this route. Edit the first two commands in measurements.tex for a one-off byline and contribution change.

To regenerate the tables and figures from the raw data, install Tectonic or pdfLaTeX and use the commands below from the project root. In [report/team.json](report/team.json), set `authors` and add entries to `members`, each with `name` (including ID if appropriate) and `contribution` (actual responsibilities). This workflow overwrites measurements.tex from the data and team.json, not the manuscript. Inspect the last page after editing.

~~~console
python -m pip install -r tools/requirements.txt
python report/build_report.py
python tools/package.py CS240-final.zip
~~~

The last command verifies the paper and bundles the report, programs, sources, fixtures and raw experiment records into a new ZIP. Choose a new filename to avoid overwriting an existing submission.

[build_report.py](report/build_report.py) checks the recorded medians and prepares the numeric tables and vector figures. The English manuscript follows [IMRaD conventions](https://writingcenter.gmu.edu/writing-resources/imrad/writing-an-imrad-report). References to the original article and the data are in the paper/ and data/ directories.
