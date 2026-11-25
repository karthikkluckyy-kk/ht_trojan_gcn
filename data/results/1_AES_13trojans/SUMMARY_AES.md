# ht_multi_v3 results

## Label-free scores (no training, no labels)

PR-AUC per design; chance level = fraction of Trojan gates (~0.0005-0.009).

| design | 1 symmetry k1 (diagnostic) | 1 symmetry k2 (diagnostic) | 1 symmetry k3 (diagnostic) | 1 symmetry mean | 2 asset orphan | 3 key-vs-plaintext contrast |
|---|---|---|---|---|---|---|
| AES-T100 | 0.624 | 0.850 | 0.170 | 0.854 | 0.026 | 0.001 |
| AES-T1100 | 0.815 | 0.695 | 0.440 | 0.921 | 0.672 | 0.002 |
| AES-T1200 | 0.696 | 0.460 | 0.463 | 0.825 | 0.077 | 0.008 |
| AES-T1600 | 0.523 | 0.325 | 0.210 | 0.348 | 0.873 | 0.028 |
| AES-T1700 | 0.593 | 0.311 | 0.294 | 0.473 | 0.401 | 0.015 |
| AES-T1800 | 0.377 | 0.055 | 0.012 | 0.129 | 0.521 | 0.004 |
| AES-T1900 | 0.529 | 0.255 | 0.255 | 0.486 | 0.006 | 0.011 |
| AES-T300 | 0.343 | 0.029 | 0.019 | 0.252 | 0.731 | 0.002 |
| AES-T500 | 0.531 | 0.282 | 0.142 | 0.322 | 0.592 | 0.004 |
| AES-T600 | 0.507 | 0.391 | 0.372 | 0.481 | 0.302 | 0.012 |
| AES-T700 | 0.822 | 0.613 | 0.170 | 0.908 | 0.577 | 0.001 |
| AES-T800 | 0.911 | 0.831 | 0.419 | 0.969 | 0.662 | 0.002 |
| AES-T900 | 0.709 | 0.496 | 0.460 | 0.832 | 0.010 | 0.007 |


R@1% (fraction of the Trojan found when inspecting the top 1% of gates):

| design | 1 symmetry k1 (diagnostic) | 1 symmetry k2 (diagnostic) | 1 symmetry k3 (diagnostic) | 1 symmetry mean | 2 asset orphan | 3 key-vs-plaintext contrast |
|---|---|---|---|---|---|---|
| AES-T100 | 0.884 | 1.000 | 1.000 | 1.000 | 0.232 | 0.000 |
| AES-T1100 | 0.972 | 0.858 | 0.862 | 0.979 | 0.982 | 0.014 |
| AES-T1200 | 0.807 | 0.499 | 0.676 | 0.841 | 0.158 | 0.006 |
| AES-T1600 | 0.341 | 0.318 | 0.328 | 0.345 | 0.996 | 0.069 |
| AES-T1700 | 0.447 | 0.252 | 0.393 | 0.466 | 0.477 | 0.000 |
| AES-T1800 | 1.000 | 0.169 | 0.039 | 0.169 | 0.721 | 0.000 |
| AES-T1900 | 0.682 | 0.335 | 0.398 | 0.498 | 0.000 | 0.000 |
| AES-T300 | 1.000 | 0.003 | 0.003 | 0.524 | 0.997 | 0.000 |
| AES-T500 | 1.000 | 0.303 | 0.298 | 0.319 | 0.766 | 0.000 |
| AES-T600 | 0.432 | 0.321 | 0.479 | 0.467 | 0.386 | 0.000 |
| AES-T700 | 1.000 | 1.000 | 0.624 | 1.000 | 0.989 | 0.011 |
| AES-T800 | 1.000 | 0.867 | 0.867 | 1.000 | 0.981 | 0.007 |
| AES-T900 | 0.815 | 0.474 | 0.694 | 0.847 | 0.035 | 0.003 |


## leave-one-FAMILY-out

Files: leave_family_out_A_vs_Aall_seeds1-2.csv, leave_family_out_all_sets_seed0.csv. Seeds per feature set: A: 3, A+sym: 1, A+flow: 1, A+con: 1, A+all: 3.


### Average over held-out designs (std = spread across designs)

| features | P | R | F1 | PR_AUC | R_at_budget |
|---|---|---|---|---|---|
| A | 0.952 ± 0.060 | 0.883 ± 0.144 | 0.908 ± 0.083 | 0.937 ± 0.100 | 0.960 ± 0.075 |
| A+sym | 1.000 ± 0.000 | 0.900 ± 0.213 | 0.932 ± 0.152 | 0.942 ± 0.142 | 0.942 ± 0.142 |
| A+flow | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| A+con | 1.000 ± 0.000 | 0.882 ± 0.285 | 0.905 ± 0.235 | 0.956 ± 0.114 | 0.971 ± 0.100 |
| A+all | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |


### R per held-out design (mean over seeds)

| held_out | family | A | A+sym | A+flow | A+con | A+all |
|---|---|---|---|---|---|---|
| AES-T100 | cdma | 0.599 | 1.000 | 1.000 | 0.333 | 1.000 |
| AES-T1100 | cdma | 0.707 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1200 | cdma | 0.986 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1600 | keyshift | 0.684 | 0.341 | 1.000 | 0.995 | 1.000 |
| AES-T1700 | keyshift | 0.999 | 0.543 | 1.000 | 0.984 | 1.000 |
| AES-T1800 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1900 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T300 | roundkey | 0.809 | 0.819 | 1.000 | 0.156 | 1.000 |
| AES-T500 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T600 | keyshift | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T700 | cdma | 0.825 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T800 | cdma | 0.889 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T900 | cdma | 0.979 | 1.000 | 1.000 | 1.000 | 1.000 |


### PR_AUC per held-out design (mean over seeds)

| held_out | family | A | A+sym | A+flow | A+con | A+all |
|---|---|---|---|---|---|---|
| AES-T100 | cdma | 0.677 | 1.000 | 1.000 | 0.612 | 1.000 |
| AES-T1100 | cdma | 0.846 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1200 | cdma | 0.995 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1600 | keyshift | 0.808 | 0.617 | 1.000 | 0.999 | 1.000 |
| AES-T1700 | keyshift | 1.000 | 0.625 | 1.000 | 0.986 | 1.000 |
| AES-T1800 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1900 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T300 | roundkey | 0.946 | 1.000 | 1.000 | 0.828 | 1.000 |
| AES-T500 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T600 | keyshift | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T700 | cdma | 0.946 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T800 | cdma | 0.971 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T900 | cdma | 0.998 | 1.000 | 1.000 | 1.000 | 1.000 |


### R_at_budget per held-out design (mean over seeds)

| held_out | family | A | A+sym | A+flow | A+con | A+all |
|---|---|---|---|---|---|---|
| AES-T100 | cdma | 0.778 | 1.000 | 1.000 | 0.638 | 1.000 |
| AES-T1100 | cdma | 0.877 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1200 | cdma | 0.998 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1600 | keyshift | 0.847 | 0.606 | 1.000 | 1.000 | 1.000 |
| AES-T1700 | keyshift | 1.000 | 0.636 | 1.000 | 0.985 | 1.000 |
| AES-T1800 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T1900 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T300 | roundkey | 1.000 | 1.000 | 1.000 | 0.997 | 1.000 |
| AES-T500 | battery | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T600 | keyshift | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T700 | cdma | 0.985 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T800 | cdma | 0.990 | 1.000 | 1.000 | 1.000 | 1.000 |
| AES-T900 | cdma | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |


### Seed variation (std over seeds, averaged over designs)

| features | P | R | F1 | PR_AUC | R_at_budget |
|---|---|---|---|---|---|
| A | 0.014 | 0.012 | 0.014 | 0.020 | 0.011 |
| A+all | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |


## leave-one-DESIGN-out (paper protocol)

Files: leave_design_out_paper_protocol.csv. Seeds per feature set: A: 1, A+all: 1.


### Average over held-out designs (std = spread across designs)

| features | P | R | F1 | PR_AUC | R_at_budget |
|---|---|---|---|---|---|
| A | 0.867 ± 0.106 | 0.941 ± 0.101 | 0.898 ± 0.087 | 0.974 ± 0.050 | 0.988 ± 0.042 |
| A+all | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |


### R per held-out design (mean over seeds)

| held_out | family | A | A+all |
|---|---|---|---|
| AES-T100 | cdma | 0.855 | 1.000 |
| AES-T1100 | cdma | 0.887 | 1.000 |
| AES-T1200 | cdma | 1.000 | 1.000 |
| AES-T1600 | keyshift | 0.684 | 1.000 |
| AES-T1700 | keyshift | 1.000 | 1.000 |
| AES-T1800 | battery | 1.000 | 1.000 |
| AES-T1900 | battery | 1.000 | 1.000 |
| AES-T300 | roundkey | 0.819 | 1.000 |
| AES-T500 | battery | 1.000 | 1.000 |
| AES-T600 | keyshift | 1.000 | 1.000 |
| AES-T700 | cdma | 0.994 | 1.000 |
| AES-T800 | cdma | 0.996 | 1.000 |
| AES-T900 | cdma | 1.000 | 1.000 |


### PR_AUC per held-out design (mean over seeds)

| held_out | family | A | A+all |
|---|---|---|---|
| AES-T100 | cdma | 0.907 | 1.000 |
| AES-T1100 | cdma | 0.966 | 1.000 |
| AES-T1200 | cdma | 1.000 | 1.000 |
| AES-T1600 | keyshift | 0.835 | 1.000 |
| AES-T1700 | keyshift | 1.000 | 1.000 |
| AES-T1800 | battery | 1.000 | 1.000 |
| AES-T1900 | battery | 1.000 | 1.000 |
| AES-T300 | roundkey | 0.954 | 1.000 |
| AES-T500 | battery | 1.000 | 1.000 |
| AES-T600 | keyshift | 1.000 | 1.000 |
| AES-T700 | cdma | 0.997 | 1.000 |
| AES-T800 | cdma | 0.998 | 1.000 |
| AES-T900 | cdma | 1.000 | 1.000 |


### R_at_budget per held-out design (mean over seeds)

| held_out | family | A | A+all |
|---|---|---|---|
| AES-T100 | cdma | 1.000 | 1.000 |
| AES-T1100 | cdma | 1.000 | 1.000 |
| AES-T1200 | cdma | 1.000 | 1.000 |
| AES-T1600 | keyshift | 0.847 | 1.000 |
| AES-T1700 | keyshift | 1.000 | 1.000 |
| AES-T1800 | battery | 1.000 | 1.000 |
| AES-T1900 | battery | 1.000 | 1.000 |
| AES-T300 | roundkey | 1.000 | 1.000 |
| AES-T500 | battery | 1.000 | 1.000 |
| AES-T600 | keyshift | 1.000 | 1.000 |
| AES-T700 | cdma | 1.000 | 1.000 |
| AES-T800 | cdma | 1.000 | 1.000 |
| AES-T900 | cdma | 1.000 | 1.000 |
