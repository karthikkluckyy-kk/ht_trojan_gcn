# Proposed method, seeds 0-2

Each circuit held out completely (AES: leave-one-family-out). Proposed = structural features + symmetry + asset flow + contrast + signal probability, design-relative features, group dropout 0.5. Values: mean ± std over seeds. Recall and precision at score > 0.5. Chance = PR-AUC of a random ranking (share of Trojan gates).

## Per circuit (mean over its designs, then mean ± std over seeds)

| circuit | chance | PR-AUC | recall | precision |
|---|---|---|---|---|
| **AES** | 0.004 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.902 ± 0.070 |
| **RSA_BasicRSA** | 0.031 | 0.582 ± 0.013 | 0.556 ± 0.001 | 0.510 ± 0.011 |
| **UART_RS232** | 0.183 | 0.654 ± 0.018 | 0.482 ± 0.013 | 0.654 ± 0.010 |

## Per design

| circuit | design | chance | PR-AUC | recall | precision |
|---|---|---|---|---|---|
| AES | AES-T100 | 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.544 ± 0.324 |
| AES | AES-T1100 | 0.002 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.792 ± 0.147 |
| AES | AES-T1200 | 0.005 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.943 ± 0.069 |
| AES | AES-T1600 | 0.006 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| AES | AES-T1700 | 0.009 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| AES | AES-T1800 | 0.003 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.994 ± 0.008 |
| AES | AES-T1900 | 0.006 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| AES | AES-T300 | 0.002 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| AES | AES-T500 | 0.004 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| AES | AES-T600 | 0.007 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 |
| AES | AES-T700 | 0.001 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.724 ± 0.195 |
| AES | AES-T800 | 0.002 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.786 ± 0.152 |
| AES | AES-T900 | 0.005 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.944 ± 0.071 |
| RSA_BasicRSA | BasicRSA-T100 | 0.013 | 0.344 ± 0.027 | 0.353 ± 0.000 | 0.206 ± 0.008 |
| RSA_BasicRSA | BasicRSA-T200 | 0.022 | 0.245 ± 0.021 | 0.227 ± 0.006 | 0.229 ± 0.009 |
| RSA_BasicRSA | BasicRSA-T300 | 0.045 | 0.829 ± 0.005 | 0.809 ± 0.010 | 0.822 ± 0.010 |
| RSA_BasicRSA | BasicRSA-T400 | 0.046 | 0.909 ± 0.012 | 0.833 ± 0.007 | 0.782 ± 0.026 |
| UART_RS232 | RS232-T100 | 0.092 | 0.168 ± 0.037 | 0.000 ± 0.000 | 0.000 ± 0.000 |
| UART_RS232 | RS232-T200 | 0.215 | 0.979 ± 0.008 | 0.922 ± 0.000 | 0.993 ± 0.010 |
| UART_RS232 | RS232-T500 | 0.398 | 0.868 ± 0.022 | 0.466 ± 0.029 | 0.985 ± 0.011 |
| UART_RS232 | RS232-T600 | 0.137 | 0.960 ± 0.010 | 0.899 ± 0.029 | 0.969 ± 0.025 |
| UART_RS232 | RS232-T800 | 0.060 | 0.074 ± 0.009 | 0.000 ± 0.000 | 0.000 ± 0.000 |
| UART_RS232 | RS232-T901 | 0.198 | 0.872 ± 0.027 | 0.608 ± 0.028 | 0.979 ± 0.015 |
