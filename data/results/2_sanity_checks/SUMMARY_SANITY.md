# ht_multi_v3 sanity checks (leave-one-family-out, A+all, seed 0)

## Check 1: training labels shuffled

Labels permuted inside every training design. `chance` is the PR-AUC of a random ranking. A real model (1.000 in the main run) should fall far towards chance. Shuffled scores near the label-free orphan rule mean the model is ranking rare feature values, not reading labels.

| held_out | family | chance | PR_AUC (shuffled) | R | P | R_at_budget | PR_AUC label-free orphan rule |
|---|---|---|---|---|---|---|---|
| AES-T100 | cdma | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.026 |
| AES-T700 | cdma | 0.001 | 0.807 | 0.856 | 0.002 | 0.845 | 0.577 |
| AES-T800 | cdma | 0.002 | 0.585 | 0.770 | 0.003 | 0.704 | 0.662 |
| AES-T900 | cdma | 0.005 | 0.008 | 0.262 | 0.003 | 0.077 | 0.010 |
| AES-T1100 | cdma | 0.002 | 0.608 | 0.777 | 0.003 | 0.684 | 0.672 |
| AES-T1200 | cdma | 0.005 | 0.065 | 0.384 | 0.003 | 0.168 | 0.077 |
| AES-T600 | keyshift | 0.007 | 0.499 | 0.494 | 1.000 | 0.497 | 0.302 |
| AES-T1600 | keyshift | 0.006 | 0.003 | 0.000 | nan | 0.000 | 0.873 |
| AES-T1700 | keyshift | 0.009 | 0.509 | 0.486 | 1.000 | 0.506 | 0.401 |
| AES-T500 | battery | 0.004 | 0.002 | 0.000 | nan | 0.000 | 0.592 |
| AES-T1800 | battery | 0.003 | 0.002 | 0.000 | nan | 0.000 | 0.521 |
| AES-T1900 | battery | 0.006 | 0.082 | 0.023 | 1.000 | 0.126 | 0.006 |
| AES-T300 | roundkey | 0.002 | 0.001 | 0.000 | 0.000 | 0.000 | 0.731 |


## Check 2: permutation importance, drop in PR_AUC when one group is shuffled

struct = paper set A, sym = idea 1, flow = idea 2, con = idea 3. Bigger drop = more important. About 0 = the model does not need that group.

| held_out | family | struct | sym | flow | con |
|---|---|---|---|---|---|
| AES-T100 | cdma | 0.000 | 0.000 | 1.000 | 0.000 |
| AES-T700 | cdma | 0.000 | 0.000 | 0.091 | 0.000 |
| AES-T800 | cdma | 0.000 | 0.000 | 0.062 | 0.000 |
| AES-T900 | cdma | -0.000 | -0.000 | 0.023 | -0.000 |
| AES-T1100 | cdma | 0.000 | 0.000 | 0.057 | 0.000 |
| AES-T1200 | cdma | 0.000 | 0.000 | 0.022 | 0.000 |
| AES-T600 | keyshift | 0.000 | 0.000 | 0.000 | 0.000 |
| AES-T1600 | keyshift | 0.000 | 0.000 | 0.630 | 0.000 |
| AES-T1700 | keyshift | -0.000 | -0.000 | 0.008 | -0.000 |
| AES-T500 | battery | 0.000 | 0.000 | 0.002 | 0.000 |
| AES-T1800 | battery | 0.000 | 0.000 | 0.000 | 0.000 |
| AES-T1900 | battery | 0.000 | 0.000 | 0.000 | 0.000 |
| AES-T300 | roundkey | 0.000 | 0.000 | 0.993 | 0.000 |
| mean | - | 0.000 | 0.000 | 0.222 | 0.000 |


## Check 2: permutation importance, drop in R when one group is shuffled

struct = paper set A, sym = idea 1, flow = idea 2, con = idea 3. Bigger drop = more important. About 0 = the model does not need that group.

| held_out | family | struct | sym | flow | con |
|---|---|---|---|---|---|
| AES-T100 | cdma | 0.000 | 0.000 | 1.000 | 0.000 |
| AES-T700 | cdma | 0.000 | 0.000 | 0.180 | 0.000 |
| AES-T800 | cdma | 0.000 | 0.000 | 0.127 | 0.000 |
| AES-T900 | cdma | 0.000 | 0.000 | 0.035 | 0.000 |
| AES-T1100 | cdma | 0.000 | 0.000 | 0.098 | 0.000 |
| AES-T1200 | cdma | 0.000 | 0.000 | 0.023 | 0.000 |
| AES-T600 | keyshift | 0.000 | 0.000 | 0.000 | 0.000 |
| AES-T1600 | keyshift | 0.000 | 0.000 | 0.719 | 0.000 |
| AES-T1700 | keyshift | 0.000 | 0.000 | 0.017 | 0.000 |
| AES-T500 | battery | 0.000 | 0.000 | 0.058 | 0.000 |
| AES-T1800 | battery | 0.000 | 0.000 | 0.017 | 0.000 |
| AES-T1900 | battery | 0.000 | 0.000 | 0.000 | 0.000 |
| AES-T300 | roundkey | 0.000 | 0.000 | 0.999 | 0.000 |
| mean | - | 0.000 | 0.000 | 0.252 | 0.000 |
