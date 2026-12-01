# Paper claims vs. this reproduction

| claim | paper | comparison | reproduced | status | pooled_test |
|---|---|---|---|---|---|
| Total energy reduction (%) | 27.9 | CEEM-ML vs EAH (primary) | 12.21 | same direction, different magnitude | CEEM-ML better; Holm p=6.9e-24, Wilcoxon-Holm p=5.7e-14, dz=2.82 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs SVC | 48.27 | same direction, different magnitude | CEEM-ML better; Holm p=2.9e-30, Wilcoxon-Holm p=5.7e-14, dz=3.92 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs RLS | 15.26 | same direction, different magnitude | CEEM-ML better; Holm p=1.2e-24, Wilcoxon-Holm p=5.7e-14, dz=2.94 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs NPA | 97.15 | same direction, different magnitude | CEEM-ML better; Holm p=3.2e-81, Wilcoxon-Holm p=5.7e-14, dz=44.57 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs DVFS_ONLY | 97.13 | same direction, different magnitude | CEEM-ML better; Holm p=5.6e-81, Wilcoxon-Holm p=5.7e-14, dz=44.03 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs LR_MMT | 12.11 | same direction, different magnitude | CEEM-ML better; Holm p=7.1e-24, Wilcoxon-Holm p=5.7e-14, dz=2.82 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs GREEDY_MIN_CI | 15.8 | same direction, different magnitude | CEEM-ML better; Holm p=3.8e-31, Wilcoxon-Holm p=5.7e-14, dz=4.11 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs GREEDY_DVFS | 2.15 | same direction, different magnitude | CEEM-ML better; Holm p=0.014, Wilcoxon-Holm p=0.028, dz=0.49 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs EAH (primary) | 89.92 | same direction, different magnitude | CEEM-ML better; Holm p=6.4e-45, Wilcoxon-Holm p=5.7e-14, dz=8.02 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs SVC | 94.54 | same direction, different magnitude | CEEM-ML better; Holm p=1.6e-43, Wilcoxon-Holm p=5.7e-14, dz=7.50 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs RLS | 88.27 | same direction, different magnitude | CEEM-ML better; Holm p=2e-43, Wilcoxon-Holm p=5.7e-14, dz=7.46 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs NPA | 99.65 | same direction, different magnitude | CEEM-ML better; Holm p=3.2e-116, Wilcoxon-Holm p=5.7e-14, dz=231.27 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs DVFS_ONLY | 99.64 | same direction, different magnitude | CEEM-ML better; Holm p=7.1e-116, Wilcoxon-Holm p=5.7e-14, dz=227.36 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs LR_MMT | 89.93 | same direction, different magnitude | CEEM-ML better; Holm p=6.4e-45, Wilcoxon-Holm p=5.7e-14, dz=8.03 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs GREEDY_MIN_CI | 18.43 | same direction, different magnitude | CEEM-ML better; Holm p=4e-24, Wilcoxon-Holm p=5.7e-14, dz=2.86 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs GREEDY_DVFS | 6.3 | same direction, different magnitude | CEEM-ML better; Holm p=0.036, Wilcoxon-Holm p=0.058, dz=0.43 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs EAH (primary) | 3.47 | same direction, different magnitude | CEEM-ML better; Holm p=0.00023, Wilcoxon-Holm p=0.00088, dz=0.68 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs SVC | 38.97 | same direction, different magnitude | CEEM-ML better; Holm p=1.1e-10, Wilcoxon-Holm p=1.1e-12, dz=1.27 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs RLS | -2.25 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.35, Wilcoxon-Holm p=0.49, dz=-0.26 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs NPA | 38.97 | same direction, different magnitude | CEEM-ML better; Holm p=1.1e-10, Wilcoxon-Holm p=1.1e-12, dz=1.27 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs DVFS_ONLY | 39.49 | same direction, different magnitude | CEEM-ML better; Holm p=7e-11, Wilcoxon-Holm p=1.1e-12, dz=1.29 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs LR_MMT | 3.09 | same direction, different magnitude | CEEM-ML better; Holm p=0.00029, Wilcoxon-Holm p=0.001, dz=0.67 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs GREEDY_MIN_CI | 0.22 | same direction, different magnitude | CEEM-ML better; Holm p=1, Wilcoxon-Holm p=1, dz=0.05 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs GREEDY_DVFS | 0.48 | same direction, different magnitude | CEEM-ML better; Holm p=1, Wilcoxon-Holm p=1, dz=0.09 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs EAH (primary) | -824.44 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.036, Wilcoxon-Holm p=0.00059, dz=-0.44 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs SVC | 53.5 | same direction, different magnitude | CEEM-ML better; Holm p=0.36, Wilcoxon-Holm p=1, dz=0.25 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs RLS | -777.78 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.036, Wilcoxon-Holm p=0.00059, dz=-0.44 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs NPA | 53.5 | same direction, different magnitude | CEEM-ML better; Holm p=0.36, Wilcoxon-Holm p=1, dz=0.25 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs DVFS_ONLY | 61.39 | same direction, different magnitude | CEEM-ML better; Holm p=0.31, Wilcoxon-Holm p=1, dz=0.28 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs LR_MMT | -328.61 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.015, Wilcoxon-Holm p=0.00059, dz=-0.49 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs GREEDY_MIN_CI | -777.78 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.036, Wilcoxon-Holm p=0.00059, dz=-0.44 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs GREEDY_DVFS | -222.78 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.089, Wilcoxon-Holm p=0.032, dz=-0.37 |
| Prediction accuracy (%) | 95.6 | LSTM workload / GBR carbon / mean (our WAPE-based definition, A-16) | 64.6 / 98.3 / 81.5 | not comparable (paper defines no formula); not reproduced under our definition |  |
| RMSE reduction vs. standalone regression (%) | 18.3 | LSTM vs linear / GBR vs linear (same inputs) | -5.7 / -4.8 | not reproduced (no RMSE reduction) |  |
| Statistical significance p < 0.01 (energy and carbon vs. baseline) | p < 0.01 | pooled paired tests vs EAH, Holm-corrected (t and Wilcoxon) | Average server utilisation: p=0.00023 (CEEM-ML better); Carbon emissions: p=6.4e-45 (CEEM-ML better); Total energy: p=6.9e-24 (CEEM-ML better); SLA violation rate: p=0.036 (CEEM-ML worse) | energy and carbon improvements significant at p < 0.01 |  |
