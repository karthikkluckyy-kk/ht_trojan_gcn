# SAFE: Detecting Unseen Hardware Trojans with Graph Convolutional Networks

Karthik Kandimalla (24BVD0094), P. Rishik Kumar (24BVD0046), Vellore Institute of Technology.

The GCN uses three golden-free feature groups:
1. symmetry breaking
2. security-asset flow
3. stimulus contrast + signal probability

It also uses design-relative features and feature-group dropout.

The benchmarks are Trust-Hub: 13 AES Trojans, 4 BasicRSA Trojans and 6 RS232 Trojans.

## Main results (seeds 0-2)
| Test | Chance | TrojanSAINT (ISCAS 2023) | Proposed |
|---|---|---|---|
| AES, unseen Trojan family: PR-AUC | 0.004 | 0.990 | **1.000** |
| BasicRSA, unseen circuit (final test): PR-AUC | 0.031 | 0.089 | **0.582** |
| RS232, unseen circuit (dev): PR-AUC | 0.183 | 0.493 | **0.654** |
| Design level, infected chips detected (calibrated) | | | **52 / 69 (75%)** |
| Design level, clean chips called clean (calibrated) | | | **57 / 69 (83%)** |

## Folders
| Path | What |
|---|---|
| `paper/` | The paper, IEEE two-column version. `main.pdf` is the compiled version; `main.tex`, `refs.bib`, `figs/` and `tables/` are the source. |
| `paper_jhss/` | **Submission to the Journal of Hardware and Systems Security** (Springer): `main.pdf` (14 pages), `title_page.pdf`, `cover_letter.pdf` |
| `ENVIRONMENT.md` | Tool and library versions |
| `paper/numbers_used_in_paper.txt` | Every number quoted in the paper, printed by `scripts/paper/make_figures_tables.py` from the result CSVs |
| `docs/SAFE_project_summary.pdf` | **Start here:** 3-page plain-English summary of the whole project (problem, flow, algorithms, results) |
| `docs/` | `CHANGES.md` records the changes made and why; `PRIOR_ART.md` is the patent and literature search; `references/` holds the cited papers (13 PDFs, with a list linking the other 6). |
| `rtl/`, `scripts/patch/`, `tb/` | AES Trust-Hub sources, the small fixes, and the testbench |
| `hosts/rtl/`, `hosts/tb/`, `hosts/src_original/` | BasicRSA and RS232 sources (fixed), their testbenches, and the unmodified Trust-Hub originals |
| `data/lib/` | Nangate45 cell library |
| `data/netlists/`, `data/netlists_hosts/` | Gate-level netlists after Yosys synthesis: AES, and BasicRSA + RS232 |
| `data/power_toggle/` | Simulation result: toggle count of every net (normal stimulus) |
| `data/power_keyvar/`, `data/power_ptvar/` | Simulation result: toggle counts with only the key, or only the data, changing |
| `data/power_high/` | Simulation result: signal probability of every net |
| `data/hosts_power/` | The same four simulation results for BasicRSA and RS232 |
| `data/results/SAFE_results_tables.xlsx` | **All result tables in one Excel file**, one plainly named sheet per paper table (built by `scripts/paper/make_excel.py`) |
| `data/results/1_AES_13trojans/` | AES feature ablation, leave-one-family-out, plus label-free scores |
| `data/results/2_sanity_checks/` | Shuffled-label check and permutation importance |
| `data/results/3_cross_circuit/` | Unseen circuits: one CSV per method (every seed, every held-out design) and its training log |
| `data/results/4_design_level/` | "Is this chip infected?" table |
| `data/results/5_trained_models_and_gate_scores/` | Every trained model of the final method (`models/seed<N>__heldout_<family or circuit>.pt`, 18 models) and the score of every gate of every tested chip, infected and clean (`gate_scores/<design>__seed<N>.csv.gz`: gate name, cell, true label, score) |
| `data/results/6_trojansaint_comparison/` | TrojanSAINT re-implementation on the same protocols: one CSV and log per held-out group (every seed; the selected run is marked) |
| `data/results/logs/`, `data/results/hosts/` | Logs of every synthesis (`yosys_*`), simulation (`sim_*`), feature and training run |

## Code
| File | What |
|---|---|
| `scripts/run_aes_flow.sh` | AES flow: synthesis, simulation, toggle counts, graphs, features, training |
| `hosts/run_rsa_uart_flow.sh` | The same flow for BasicRSA and RS232 |
| `scripts/build_graphs.py` | Netlist to graph (one node per gate) |
| `scripts/features.py` | The three feature groups + signal probability, and the label-free scores |
| `scripts/train_loo.py` | GCN training and leave-one-out testing (by family, design or circuit), plus the sanity checks |
| `scripts/vcd_toggles.py`, `scripts/lib2v.py` | VCD to toggle counts / signal probability; liberty file to simulation models |
| `scripts/summarize_aes.py` | Turns the AES result CSVs into tables |
| `scripts/check_saved_model.py` | Reloads a saved model, re-scores a design, and checks the result against the saved gate scores and PR-AUC (e.g. `--model seed0__heldout_rsa.pt --design BasicRSA-T100`) |
| `scripts/trojansaint_baseline.py` | TrojanSAINT re-implementation, following the authors' released code |
| `scripts/experiments/1_...10_` | The exact command of every experiment, in run order |
| `scripts/paper/make_figures_tables.py` | Builds every figure and table of the paper from `data/results/` |

## Run
```
bash scripts/run_aes_flow.sh getlib          # download Nangate45 (once)
bash scripts/run_aes_flow.sh all             # AES: synthesis ... features ... training
bash hosts/run_rsa_uart_flow.sh              # BasicRSA + RS232
bash scripts/experiments/7_proposed_method_3_seeds.sh
bash scripts/experiments/10_trojansaint_comparison.sh   # about 5 h on a laptop
python3 scripts/experiments/8_design_level_table.py; python3 scripts/experiments/9_seed_summary.py
python3 scripts/paper/make_figures_tables.py
```

The graph files (`data/graphs/*.pt`, 2.5 GB) are not included in the zip. Rebuild them from the netlists and simulation results with:
- `bash scripts/run_aes_flow.sh graphs`
- `bash scripts/run_aes_flow.sh priors`
- `bash scripts/experiments/6_clean_chip_features.sh`

Tools: Yosys, Icarus Verilog, Python 3 with PyTorch, PyTorch Geometric, scikit-learn, pandas and matplotlib.
