# Predictor metrics (held-out 20 % test splits)

Accuracy = 100·(1 − Σ|e|/Σ|y|) (our definition, A-16). RMSE reductions are relative to the named baseline on the same test rows.

| target | model | n | rmse | mae | accuracy_pct | r2 | rmse_reduction_vs_linear_pct | rmse_reduction_vs_persistence_pct | cv_rmse_mean | cv_rmse_std | cv_mae_mean | cv_mae_std |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| workload (VM CPU utilisation) | LSTM | 2000 | 0.057 | 0.0353 | 64.6463 | 0.6805 | -5.6876 | 2.1073 | 0.0623 | 0.0233 | 0.0406 | 0.0084 |
| workload (VM CPU utilisation) | Persistence | 2000 | 0.0582 | 0.0302 | 69.752 | 0.6666 | -7.9627 | 0.0 | nan | nan | nan | nan |
| workload (VM CPU utilisation) | Linear regression | 2000 | 0.0539 | 0.0327 | 67.2432 | 0.7139 | 0.0 | 7.3754 | nan | nan | nan | nan |
| carbon intensity (gCO2/kWh) | GBR | 695 | 11.3533 | 7.2553 | 97.967 | 0.9987 | -0.1932 | 10.8701 | 12.18 | 4.0173 | 7.4061 | 2.0064 |
| carbon intensity (gCO2/kWh) | Persistence | 695 | 12.7379 | 7.9928 | 97.7604 | 0.9983 | -12.4125 | 0.0 | nan | nan | nan | nan |
| carbon intensity (gCO2/kWh) | Linear regression | 695 | 11.3314 | 7.6858 | 97.8464 | 0.9987 | 0.0 | 11.042 | nan | nan | nan | nan |

Hybrid summary (mean over the two targets of the paper's model pair LSTM + GBR): accuracy 81.31 %, RMSE reduction vs. linear regression -2.94 % (paper claims 95.6 % and 18.3 %).
