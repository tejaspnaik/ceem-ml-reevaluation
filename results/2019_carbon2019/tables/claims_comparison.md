# Paper claims vs. this reproduction

| claim | paper | comparison | reproduced | status | pooled_test |
|---|---|---|---|---|---|
| Total energy reduction (%) | 27.9 | CEEM-ML vs EAH (primary) | 14.78 | same direction, different magnitude | CEEM-ML better; Holm p=1.3e-28, Wilcoxon-Holm p=2.1e-14, dz=3.52 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs SVC | 49.71 | same direction, different magnitude | CEEM-ML better; Holm p=1.5e-30, Wilcoxon-Holm p=2.1e-14, dz=3.89 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs RLS | 17.34 | same direction, different magnitude | CEEM-ML better; Holm p=3.3e-31, Wilcoxon-Holm p=2.1e-14, dz=4.03 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs EAH (primary) | 94.55 | same direction, different magnitude | CEEM-ML better; Holm p=1.3e-44, Wilcoxon-Holm p=2.1e-14, dz=7.75 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs SVC | 96.65 | same direction, different magnitude | CEEM-ML better; Holm p=6.1e-49, Wilcoxon-Holm p=2.1e-14, dz=9.55 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs RLS | 93.86 | same direction, different magnitude | CEEM-ML better; Holm p=1.2e-44, Wilcoxon-Holm p=2.1e-14, dz=7.77 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs EAH (primary) | 2.6 | same direction, different magnitude | CEEM-ML better; Holm p=0.00088, Wilcoxon-Holm p=0.0056, dz=0.57 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs SVC | 37.75 | same direction, different magnitude | CEEM-ML better; Holm p=3.9e-11, Wilcoxon-Holm p=4.6e-13, dz=1.27 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs RLS | -1.13 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.18, Wilcoxon-Holm p=0.37, dz=-0.20 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs EAH (primary) | -868.89 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.013, Wilcoxon-Holm p=0.0002, dz=-0.44 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs SVC | 52.42 | same direction, different magnitude | CEEM-ML better; Holm p=0.18, Wilcoxon-Holm p=0.39, dz=0.24 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs RLS | -796.51 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.013, Wilcoxon-Holm p=0.0002, dz=-0.44 |
| Prediction accuracy (%) | 95.6 | LSTM workload / GBR carbon / mean (our WAPE-based definition, A-16) | 64.6 / 98.0 / 81.3 | not comparable (paper defines no formula); not reproduced under our definition |  |
| RMSE reduction vs. standalone regression (%) | 18.3 | LSTM vs linear / GBR vs linear (same inputs) | -5.7 / -0.2 | not reproduced (no RMSE reduction) |  |
| Statistical significance p < 0.01 (energy and carbon vs. baseline) | p < 0.01 | pooled paired tests vs EAH, Holm-corrected (t and Wilcoxon) | Average server utilisation: p=0.00088 (CEEM-ML better); Carbon emissions: p=1.3e-44 (CEEM-ML better); Total energy: p=1.3e-28 (CEEM-ML better); SLA violation rate: p=0.013 (CEEM-ML worse) | energy and carbon improvements significant at p < 0.01 |  |
