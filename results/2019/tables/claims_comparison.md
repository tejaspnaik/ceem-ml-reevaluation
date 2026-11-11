# Paper claims vs. this reproduction

| claim | paper | comparison | reproduced | status | pooled_test |
|---|---|---|---|---|---|
| Total energy reduction (%) | 27.9 | CEEM-ML vs EAH (primary) | 14.8 | same direction, different magnitude | CEEM-ML better; Holm p=2e-28, Wilcoxon-Holm p=2.1e-14, dz=3.49 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs SVC | 49.73 | same direction, different magnitude | CEEM-ML better; Holm p=1.1e-30, Wilcoxon-Holm p=2.1e-14, dz=3.93 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs RLS | 16.81 | same direction, different magnitude | CEEM-ML better; Holm p=2.8e-29, Wilcoxon-Holm p=2.1e-14, dz=3.65 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs EAH (primary) | 91.02 | same direction, different magnitude | CEEM-ML better; Holm p=1.2e-42, Wilcoxon-Holm p=2.1e-14, dz=7.04 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs SVC | 94.58 | same direction, different magnitude | CEEM-ML better; Holm p=1.3e-47, Wilcoxon-Holm p=2.1e-14, dz=8.97 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs RLS | 89.84 | same direction, different magnitude | CEEM-ML better; Holm p=1.2e-42, Wilcoxon-Holm p=2.1e-14, dz=7.07 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs EAH (primary) | 2.98 | same direction, different magnitude | CEEM-ML better; Holm p=0.0004, Wilcoxon-Holm p=0.002, dz=0.61 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs SVC | 38.31 | same direction, different magnitude | CEEM-ML better; Holm p=2.9e-11, Wilcoxon-Holm p=4.6e-13, dz=1.28 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs RLS | -0.78 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.73, Wilcoxon-Holm p=0.83, dz=-0.05 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs EAH (primary) | -842.22 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.013, Wilcoxon-Holm p=0.00016, dz=-0.44 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs SVC | 53.33 | same direction, different magnitude | CEEM-ML better; Holm p=0.18, Wilcoxon-Holm p=0.78, dz=0.25 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs RLS | -862.96 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.013, Wilcoxon-Holm p=0.00016, dz=-0.43 |
| Prediction accuracy (%) | 95.6 | LSTM workload / GBR carbon / mean (our WAPE-based definition, A-16) | 64.6 / 96.7 / 80.7 | not comparable (paper defines no formula); not reproduced under our definition |  |
| RMSE reduction vs. standalone regression (%) | 18.3 | LSTM vs linear / GBR vs linear (same inputs) | -5.7 / -2.7 | not reproduced (no RMSE reduction) |  |
| Statistical significance p < 0.01 (energy and carbon vs. baseline) | p < 0.01 | pooled paired tests vs EAH, Holm-corrected (t and Wilcoxon) | Average server utilisation: p=0.0004 (CEEM-ML better); Carbon emissions: p=1.2e-42 (CEEM-ML better); Total energy: p=2e-28 (CEEM-ML better); SLA violation rate: p=0.013 (CEEM-ML worse) | energy and carbon improvements significant at p < 0.01 |  |
