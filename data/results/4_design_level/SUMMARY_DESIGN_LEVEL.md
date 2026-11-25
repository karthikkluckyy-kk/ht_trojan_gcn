# Design-level comparison: is this chip infected?

Each held-out Trojan design and its own Trojan-free version are scored by the same model (trained without that circuit). Yasaei et al. (IEEE TCAD 2025) answer this question at design level only (84% recall reported).

- **chip score** = highest gate score in the chip, the same way for infected and clean chip. Main: raw score (0-1), fixed in advance. Secondary (chosen after seeing the raw result): neighbour-smoothed score.
- **fixed 0.5 rule**: infected when any gate scores above 0.5.
- **calibrated rule**: infected when the chip score is above T = highest chip score of the clean chips of the *other* circuits (same seed). The test circuit's own clean chip is never used.
- Seeds 0-2 pooled: 23 Trojan designs x 3 seeds = 69 tests. RSA / UART: all Trojan designs of a host share one clean design, so a clean-chip result there is one chip counted once per Trojan design.

## proposed

| circuit | infected (0.5) | clean (0.5) | infected (calibrated, raw) | clean (calibrated, raw) | infected (calibrated, smoothed) | clean (calibrated, smoothed) |
|---|---|---|---|---|---|---|
| AES | 39 / 39 (100%) | 12 / 39 (31%) | 39 / 39 (100%) | 39 / 39 (100%) | 39 / 39 (100%) | 39 / 39 (100%) |
| RSA_BasicRSA | 12 / 12 (100%) | 0 / 12 (0%) | 12 / 12 (100%) | 0 / 12 (0%) | 12 / 12 (100%) | 0 / 12 (0%) |
| UART_RS232 | 18 / 18 (100%) | 0 / 18 (0%) | 1 / 18 (6%) | 18 / 18 (100%) | 11 / 18 (61%) | 18 / 18 (100%) |
| **all** | 69 / 69 (100%) | 12 / 69 (17%) | 52 / 69 (75%) | 57 / 69 (83%) | 62 / 69 (90%) | 57 / 69 (83%) |

Per design, seed 0 (proposed):

| circuit | design | raw: infected | raw: clean | raw: T | smoothed: infected | smoothed: clean | smoothed: T |
|---|---|---|---|---|---|---|---|
| AES | AES-T100 | 1.000 | 0.886 | 0.993 | 1.087 | 0.773 | 0.994 |
| AES | AES-T700 | 1.000 | 0.886 | 0.993 | 2.034 | 0.773 | 0.994 |
| AES | AES-T800 | 1.000 | 0.886 | 0.993 | 2.018 | 0.773 | 0.994 |
| AES | AES-T900 | 1.000 | 0.886 | 0.993 | 1.993 | 0.773 | 0.994 |
| AES | AES-T1100 | 1.000 | 0.886 | 0.993 | 1.629 | 0.773 | 0.994 |
| AES | AES-T1200 | 1.000 | 0.886 | 0.993 | 1.636 | 0.773 | 0.994 |
| AES | AES-T600 | 1.000 | 0.457 | 0.993 | 3.337 | 0.364 | 0.994 |
| AES | AES-T1600 | 1.000 | 0.457 | 0.993 | 3.917 | 0.364 | 0.994 |
| AES | AES-T1700 | 1.000 | 0.457 | 0.993 | 3.910 | 0.364 | 0.994 |
| AES | AES-T500 | 1.000 | 0.762 | 0.993 | 3.381 | 0.628 | 0.994 |
| AES | AES-T1800 | 1.000 | 0.762 | 0.993 | 3.364 | 0.628 | 0.994 |
| AES | AES-T1900 | 1.000 | 0.762 | 0.993 | 3.364 | 0.628 | 0.994 |
| AES | AES-T300 | 1.000 | 0.743 | 0.993 | 1.679 | 0.619 | 0.994 |
| RSA_BasicRSA | BasicRSA-T100 | 0.999 | 0.993 | 0.886 | 1.053 | 0.994 | 0.827 |
| RSA_BasicRSA | BasicRSA-T200 | 1.000 | 0.993 | 0.886 | 1.097 | 0.994 | 0.827 |
| RSA_BasicRSA | BasicRSA-T300 | 1.000 | 0.993 | 0.886 | 1.233 | 0.994 | 0.827 |
| RSA_BasicRSA | BasicRSA-T400 | 1.000 | 0.993 | 0.886 | 1.234 | 0.994 | 0.827 |
| UART_RS232 | RS232-T100 | 0.713 | 0.869 | 0.993 | 0.683 | 0.827 | 0.994 |
| UART_RS232 | RS232-T200 | 0.987 | 0.869 | 0.993 | 1.088 | 0.827 | 0.994 |
| UART_RS232 | RS232-T800 | 0.795 | 0.869 | 0.993 | 0.765 | 0.827 | 0.994 |
| UART_RS232 | RS232-T500 | 0.971 | 0.869 | 0.993 | 1.034 | 0.827 | 0.994 |
| UART_RS232 | RS232-T600 | 0.988 | 0.869 | 0.993 | 1.071 | 0.827 | 0.994 |
| UART_RS232 | RS232-T901 | 0.989 | 0.869 | 0.993 | 1.061 | 0.827 | 0.994 |

