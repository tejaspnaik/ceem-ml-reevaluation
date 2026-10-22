# Paper claims vs. this reproduction

| claim | paper | comparison | reproduced | status | pooled_test |
|---|---|---|---|---|---|
| Total energy reduction (%) | 27.9 | CEEM-ML vs EAH (primary) | 4.62 | same direction, different magnitude | CEEM-ML better; Holm p=1.4e-07, Wilcoxon-Holm p=1.2e-06, dz=0.60 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs SVC | 30.56 | reproduced (within 5 pp) | CEEM-ML better; Holm p=6.8e-58, Wilcoxon-Holm p=4.7e-17, dz=3.62 |
| Total energy reduction (%) | 27.9 | CEEM-ML vs RLS | 12.22 | same direction, different magnitude | CEEM-ML better; Holm p=1.8e-30, Wilcoxon-Holm p=4.7e-17, dz=1.71 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs EAH (primary) | 85.94 | same direction, different magnitude | CEEM-ML better; Holm p=1.2e-94, Wilcoxon-Holm p=4.7e-17, dz=8.78 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs SVC | 90.06 | same direction, different magnitude | CEEM-ML better; Holm p=2.5e-120, Wilcoxon-Holm p=4.7e-17, dz=16.03 |
| Carbon emissions reduction (%) | 30.6 | CEEM-ML vs RLS | 82.58 | same direction, different magnitude | CEEM-ML better; Holm p=1.8e-85, Wilcoxon-Holm p=4.7e-17, dz=7.06 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs EAH (primary) | -10.32 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=2e-32, Wilcoxon-Holm p=2.1e-16, dz=-1.82 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs SVC | 18.69 | reproduced (within 5 pp) | CEEM-ML better; Holm p=1.1e-17, Wilcoxon-Holm p=1.8e-12, dz=1.08 |
| Average server utilisation improvement (%) | 21.4 | CEEM-ML vs RLS | -10.03 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=1.1e-31, Wilcoxon-Holm p=6.1e-17, dz=-1.78 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs EAH (primary) | -107.54 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=4e-07, Wilcoxon-Holm p=1.5e-08, dz=-0.57 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs SVC | -26.54 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=0.25, Wilcoxon-Holm p=0.062, dz=-0.12 |
| SLA violation rate reduction (%) | 17.2 | CEEM-ML vs RLS | -102.95 | not reproduced (opposite direction) | CEEM-ML worse; Holm p=4e-07, Wilcoxon-Holm p=1.1e-08, dz=-0.57 |
| Prediction accuracy (%) | 95.6 | LSTM workload / GBR carbon / mean (our WAPE-based definition, A-16) | 70.6 / 96.7 / 83.7 | not comparable (paper defines no formula); not reproduced under our definition |  |
| RMSE reduction vs. standalone regression (%) | 18.3 | LSTM vs linear / GBR vs linear (same inputs) | -0.5 / -2.7 | not reproduced (no RMSE reduction) |  |
| Statistical significance p < 0.01 (energy and carbon vs. baseline) | p < 0.01 | pooled paired tests vs EAH, Holm-corrected (t and Wilcoxon) | Average server utilisation: p=2e-32 (CEEM-ML worse); Carbon emissions: p=1.2e-94 (CEEM-ML better); Total energy: p=1.4e-07 (CEEM-ML better); SLA violation rate: p=4e-07 (CEEM-ML worse) | energy and carbon improvements significant at p < 0.01; significantly worse: Average server utilisation, SLA violation rate |  |
