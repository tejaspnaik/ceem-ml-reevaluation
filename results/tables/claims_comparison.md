# Paper claims vs. this reproduction

| claim | paper | comparison | reproduced | status | pooled_test |
|---|---|---|---|---|---|
| Total energy reduction (%) | 27.9 | CEEM-ML vs EAH (primary) | 4.64 | same direction, different magnitude | CEEM-ML better; Holm p=2.8e-07, Wilcoxon-Holm p=2.7e-06, dz=0.57 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs SVC | 30.56 | reproduced (within 5 pp) | CEEM-ML better; Holm p=1.4e-57, Wilcoxon-Holm p=4.7e-17, dz=3.59 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs RLS | 11.78 | same direction, different magnitude | CEEM-ML better; Holm p=4.5e-28, Wilcoxon-Holm p=1.3e-16, dz=1.58 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs EAH (primary) | 85.91 | same direction, different magnitude | CEEM-ML better; Holm p=3.4e-94, Wilcoxon-Holm p=4.7e-17, dz=8.68 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs SVC | 90.04 | same direction, different magnitude | CEEM-ML better; Holm p=9.6e-120, Wilcoxon-Holm p=4.7e-17, dz=15.81 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs RLS | 82.96 | same direction, different magnitude | CEEM-ML better; Holm p=4.1e-85, Wilcoxon-Holm p=4.7e-17, dz=7.00 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs EAH (primary) | -10.36 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=7.7e-30, Wilcoxon-Holm p=2.5e-16, dz=-1.68 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs SVC | 18.69 | reproduced (within 5 pp) | CEEM-ML better; Holm p=1.3e-17, Wilcoxon-Holm p=2e-12, dz=1.07 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs RLS | -10.62 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=1.7e-29, Wilcoxon-Holm p=1.3e-16, dz=-1.66 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs EAH (primary) | -112.83 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=2.4e-08, Wilcoxon-Holm p=8.4e-09, dz=-0.64 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs SVC | -28.24 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.2, Wilcoxon-Holm p=0.042, dz=-0.13 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs RLS | -125.52 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=2.7e-08, Wilcoxon-Holm p=1.4e-08, dz=-0.63 |
| Prediction accuracy (%) | 95.6 | LSTM workload / GBR carbon / mean (our WAPE-based definition, A-16) | 70.6 / 96.7 / 83.7 | not comparable (paper defines no formula); not reproduced under our definition |  |
| RMSE reduction vs. standalone regression (%) | 18.3 | LSTM vs linear / GBR vs linear (same inputs) | -0.5 / -2.7 | not reproduced (no RMSE reduction) |  |
| Statistical significance p < 0.01 (energy and carbon vs. baseline) | p < 0.01 | pooled paired tests vs EAH, Holm-corrected (t and Wilcoxon) | Average server utilisation: p=7.7e-30 (CEEM-ML worse); Carbon emissions: p=3.4e-94 (CEEM-ML better); Total energy: p=2.8e-07 (CEEM-ML better); SLA violation rate: p=2.4e-08 (CEEM-ML worse) | energy and carbon improvements significant at p < 0.01; significantly worse: Average server utilisation, SLA violation rate |  |
