# Field-derived inputs

These are small, derived **tree descriptors**, not raw grids. All solvers see the same nodes, weights and ordering. The .tree files alone suffice to rerun the experiments. To regenerate them from upstream data, use Python 3.10+ and NumPy 2.1.3. The converter checks the raw inputs by SHA-256.

## Flow

The [2D flow around a cylinder](https://people.kth.se/~weinkauf/notes/cylinder2d.html) was simulated by Tino Weinkauf using the free Gerris Flow Solver. Source: [Cylinder2D.7z](https://www.csc.kth.se/~weinkauf/datasets/Cylinder2D.7z). Extract Cylinder2D.am with 7-Zip. Data credit:

- T. Weinkauf and H. Theisel. Streak Lines as Tangent Curves of a Derived Vector Field. IEEE TVCG 16(6), 1225–1234, 2010.
- S. Popinet. Free Computational Fluid Dynamics. ClusterWorld 2(6), 2004.

SHA-256 (Cylinder2D.am): `8237e11039167d5ec5afc53fd71cb42a7c3d216714351de03645bf001089c734`.

Read little-endian float pairs on a 400 × 50 × 1001 grid. Convert each component to double, compute speed and round to 0.001 units. Sweep the speed sublevels on zero-based frames 0, 1, 19, 38, 75, 150, 225, 300. Keep competing components with prominence at least 15 integer ticks. Each comparison fixes frame 0 and varies the second frame. The selection probes known recurrence scales; it is not a blind estimate of the period.

## Elevation

[Mapzen / Tilezen Terrain Tiles on AWS](https://registry.opendata.aws/terrain-tiles/), [Skadi N37W120](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N37/N37W120.hgt.gz), California, USA. Elevation sources include USGS and NASA/NGA data; see [source list](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md) and [attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Only the derived peak trees for the stated U.S. patch are included. Processing and interpretation here are the project's own.

SHA-256 (N37W120.hgt.gz): `411a4f04ca8667a7ad5d1cdb61721528c07fbf44da5fe5da495e0a12cc471359`.

Use a big-endian 3601 × 3601 signed int16 height tile. Slice [770:1027,1310:1567] with strides 1, 2, 4, 8 in both directions. A sublevel sweep of **negated** heights yields a peak tree. Threshold: 8 meters. No rescaling of edge lengths by grid size. This is a resolution check, not a validation of a terrain engine or a spatial similarity metric.

## Reproduce

From the project root:

~~~console
python tools/prepare.py --flow raw/Cylinder2D.am --dem raw/N37W120.hgt.gz --out rerun/trees
~~~

Only one of the two source flags is necessary to prepare that family. Both use four-neighbor connectivity, stable row-major ties, equal-level saddle coalescence, elder-rule filtering and a root one integer tick beyond the largest sweep level. Input preprocessing is not part of the solver timings. Thresholds never vary between solvers. Raw data retain the rights of their respective providers.
