# Wording fidelity: canonical scores (generated, do not hand-edit)

Measurement only -- see `../WORDING_FIDELITY_FINDINGS.md` for what this found. Regenerate with `python3 scoring/wording_fidelity.py`.

| case | tier | level | semantic nodes | verbatim-node rate | extractive coverage (>=1 / >=2 / >=3) | novel spans (>=3 tok) | longest novel span |
|---|---|---|---|---|---|---|---|
| causality-heavy-explain | sonnet | skim | 15 | 0.2667 | 0.7778 / 0.2778 / 0.0 | 2 | 15 |
| causality-heavy-explain | sonnet | standard | 30 | 0.2 | 0.8529 / 0.5368 / 0.3162 | 7 | 12 |
| causality-heavy-explain | sonnet | deep | 42 | 0.1667 | 0.866 / 0.6701 / 0.5395 | 15 | 8 |
| causality-heavy-explain | sonnet-v0.10.0 | standard | 27 | 0.0741 | 0.9516 / 0.8161 / 0.7516 | 8 | 8 |
| cause-chain-reversal | haiku | skim | 3 | 0.0 | 0.8462 / 0.3077 / 0.0 | 2 | 6 |
| cause-chain-reversal | haiku | standard | 14 | 0.2143 | 0.7895 / 0.4035 / 0.0526 | 5 | 11 |
| cause-chain-reversal | haiku | deep | 22 | 0.0455 | 0.7568 / 0.4414 / 0.1892 | 9 | 9 |
| cause-chain-reversal | sonnet | skim | 22 | 0.0455 | 0.7313 / 0.2388 / 0.0 | 6 | 25 |
| cause-chain-reversal | sonnet | standard | 41 | 0.0732 | 0.8914 / 0.7157 / 0.5623 | 15 | 9 |
| cause-chain-reversal | sonnet | deep | 44 | 0.0682 | 0.8846 / 0.7143 / 0.5385 | 17 | 9 |
| cause-chain-reversal | sonnet-v0.10.0 | standard | 31 | 0.2903 | 0.9455 / 0.7891 / 0.6582 | 7 | 6 |
| migration-tristate | haiku | skim | 6 | 0.0 | 0.8333 / 0.3333 / 0.0 | 2 | 7 |
| migration-tristate | haiku | standard | 25 | 0.12 | 0.7938 / 0.4742 / 0.3093 | 7 | 12 |
| migration-tristate | haiku | deep | 45 | 0.1778 | 0.8213 / 0.6135 / 0.4396 | 11 | 9 |
| migration-tristate | sonnet | skim | 10 | 0.5 | 0.5882 / 0.1176 / 0.0 | 1 | 15 |
| migration-tristate | sonnet | standard | 27 | 0.1852 | 0.7949 / 0.5043 / 0.2991 | 8 | 11 |
| migration-tristate | sonnet | deep | 40 | 0.175 | 0.8322 / 0.5906 / 0.3624 | 10 | 11 |
| migration-tristate | sonnet-v0.10.0 | standard | 36 | 0.3889 | 0.9273 / 0.8364 / 0.7636 | 4 | 4 |
| near-identical-numbers | opus-v0.10.0 | standard | 58 | 0.569 | 0.9213 / 0.8148 / 0.6667 | 6 | 9 |
| near-identical-numbers | opus-v0.10.0-nolint | standard | 44 | 0.5 | 0.9277 / 0.8298 / 0.7447 | 4 | 9 |
| near-identical-numbers | sonnet | skim | 8 | 0.25 | 0.6905 / 0.5238 / 0.0 | 2 | 7 |
| near-identical-numbers | sonnet | standard | 20 | 0.3 | 0.8777 / 0.7626 / 0.446 | 3 | 5 |
| near-identical-numbers | sonnet | deep | 28 | 0.2857 | 0.9018 / 0.7946 / 0.6071 | 6 | 7 |
| near-identical-numbers | sonnet-v0.10.0 | standard | 37 | 0.4595 | 0.9551 / 0.898 / 0.849 | 5 | 4 |
| near-identical-numbers | sonnet-v0.10.0-nolint | standard | 38 | 0.3947 | 0.9397 / 0.8233 / 0.7284 | 5 | 5 |
| negation-and-true-peers | sonnet | skim | 18 | 0.5 | 0.6429 / 0.3571 / 0.0 | 4 | 5 |
| negation-and-true-peers | sonnet | standard | 31 | 0.3871 | 0.9175 / 0.8093 / 0.6649 | 3 | 6 |
| negation-and-true-peers | sonnet | deep | 47 | 0.4255 | 0.8866 / 0.7577 / 0.5619 | 5 | 5 |
| negation-and-true-peers | sonnet-v0.10.0 | standard | 33 | 0.3939 | 0.918 / 0.8525 / 0.7104 | 3 | 4 |
| real-benchmark-archaeology | sonnet | skim | 18 | 0.0 | 0.8571 / 0.3214 / 0.0714 | 3 | 20 |
| real-benchmark-archaeology | sonnet | standard | 32 | 0.0938 | 0.8506 / 0.4221 / 0.1883 | 13 | 12 |
| real-benchmark-archaeology | sonnet | deep | 43 | 0.1163 | 0.8874 / 0.6792 / 0.4949 | 15 | 10 |
| real-benchmark-archaeology | sonnet-v0.10.0 | standard | 48 | 0.3125 | 0.9488 / 0.8283 / 0.75 | 10 | 5 |
| real-hook-discovery | opus-v0.10.0 | standard | 21 | 0.1905 | 0.8742 / 0.7673 / 0.6667 | 5 | 7 |
| real-hook-discovery | opus-v0.10.0-nolint | standard | 26 | 0.1538 | 0.8974 / 0.8205 / 0.759 | 6 | 5 |
| real-hook-discovery | sonnet | skim | 10 | 0.2 | 0.7179 / 0.4359 / 0.2308 | 4 | 10 |
| real-hook-discovery | sonnet | standard | 17 | 0.1176 | 0.7685 / 0.5648 / 0.4167 | 5 | 9 |
| real-hook-discovery | sonnet | deep | 24 | 0.1667 | 0.8252 / 0.6923 / 0.5524 | 7 | 7 |
| real-hook-discovery | sonnet-v0.10.0 | standard | 22 | 0.1364 | 0.8854 / 0.7708 / 0.6875 | 8 | 6 |
| real-hook-discovery | sonnet-v0.10.0-nolint | standard | 23 | 0.1304 | 0.8788 / 0.7333 / 0.6364 | 8 | 5 |
| registrar-hedge | haiku | skim | 7 | 0.2857 | 0.7941 / 0.5294 / 0.4706 | 4 | 5 |
| registrar-hedge | haiku | standard | 26 | 0.2692 | 0.8182 / 0.5455 / 0.3515 | 9 | 15 |
| registrar-hedge | haiku | deep | 53 | 0.0566 | 0.7653 / 0.4762 / 0.2857 | 18 | 23 |
| registrar-hedge | opus-v0.10.0 | standard | 63 | 0.381 | 0.8787 / 0.7169 / 0.5404 | 12 | 5 |
| registrar-hedge | opus-v0.10.0-nolint | standard | 48 | 0.4375 | 0.9191 / 0.7929 / 0.6699 | 8 | 5 |
| registrar-hedge | opus-v0.4.12 | skim | 45 | 0.4 | 0.8393 / 0.5833 / 0.4405 | 12 | 12 |
| registrar-hedge | opus-v0.4.12 | standard | 74 | 0.4054 | 0.8415 / 0.6657 / 0.5216 | 20 | 7 |
| registrar-hedge | opus-v0.4.12 | deep | 105 | 0.3238 | 0.7841 / 0.5418 / 0.4155 | 31 | 12 |
| registrar-hedge | opus-v0.5.0b1 | skim | 17 | 0.2941 | 0.8587 / 0.587 / 0.5 | 5 | 11 |
| registrar-hedge | opus-v0.5.0b1 | standard | 50 | 0.34 | 0.8636 / 0.6227 / 0.5318 | 11 | 12 |
| registrar-hedge | opus-v0.5.0b1 | deep | 103 | 0.2816 | 0.8352 / 0.6192 / 0.5256 | 19 | 13 |
| registrar-hedge | sonnet | skim | 7 | 0.2857 | 0.7941 / 0.5294 / 0.4706 | 4 | 5 |
| registrar-hedge | sonnet | standard | 26 | 0.2692 | 0.8182 / 0.5455 / 0.3515 | 9 | 15 |
| registrar-hedge | sonnet | deep | 53 | 0.0566 | 0.7653 / 0.4762 / 0.2857 | 18 | 23 |
| registrar-hedge | sonnet-v0.10.0 | standard | 45 | 0.2 | 0.8895 / 0.7025 / 0.6119 | 13 | 10 |
| registrar-hedge | sonnet-v0.10.0-nolint | standard | 48 | 0.2083 | 0.8899 / 0.687 / 0.5768 | 16 | 14 |
| synthetic-scale-verylarge | haiku | skim | 12 | 0.3333 | 0.8776 / 0.4286 / 0.2245 | 4 | 10 |
| synthetic-scale-verylarge | haiku | standard | 45 | 0.2 | 0.8923 / 0.4462 / 0.1795 | 17 | 11 |
| synthetic-scale-verylarge | haiku | deep | 114 | 0.1491 | 0.9612 / 0.6979 / 0.4168 | 23 | 14 |
| synthetic-scale-verylarge | sonnet | skim | 15 | 0.2 | 0.7895 / 0.2632 / 0.1228 | 5 | 16 |
| synthetic-scale-verylarge | sonnet | standard | 39 | 0.1282 | 0.9265 / 0.6544 / 0.4632 | 18 | 30 |
| synthetic-scale-verylarge | sonnet | deep | 62 | 0.2097 | 0.9786 / 0.8549 / 0.7739 | 18 | 11 |
| synthetic-scale-verylarge | sonnet-v0.10.0 | standard | 72 | 0.2222 | 0.9737 / 0.8246 / 0.7291 | 22 | 7 |

## Verbatim-node rate by role (concept/attribute/enumerator/explanation), aggregated across all cases

| role | nodes | verbatim | verbatim-node rate |
|---|---|---|---|
| attribute | 549 | 141 | 0.2568 |
| concept | 253 | 124 | 0.4901 |
| enumerator | 767 | 208 | 0.2712 |
| explanation | 686 | 98 | 0.1429 |
