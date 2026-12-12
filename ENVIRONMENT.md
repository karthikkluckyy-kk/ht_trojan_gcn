# Software versions used for every result

| Tool | Version |
|---|---|
| OS | Ubuntu Linux, CPU only (no GPU) |
| Yosys | 0.52 |
| Icarus Verilog | 12.0 |
| Cell library | Nangate 45 nm Open Cell Library (typical) |
| Python | 3.14.7 |
| PyTorch | 2.14.0 (CPU) |
| PyTorch Geometric | 2.8.1 |
| scikit-learn | 1.9.1 |
| pandas | 3.0.6 |
| numpy | 2.5.2 |
| matplotlib | 3.11.2 |
| LaTeX | tectonic (conda-forge) |

Seeds 0, 1 and 2 are set in `scripts/train_loo.py`. A re-run gives the same numbers: seed 0 of the final method was run twice and matched exactly.
