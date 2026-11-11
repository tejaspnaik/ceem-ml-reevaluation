# Predictor metrics (held-out 20 % test splits)

Accuracy = 100·(1 − Σ|e|/Σ|y|) (our definition, A-16). RMSE reductions are relative to the named baseline on the same test rows.

| target | model | n | rmse | mae | accuracy_pct | r2 | rmse_reduction_vs_linear_pct | rmse_reduction_vs_persistence_pct | cv_rmse_mean | cv_rmse_std | cv_mae_mean | cv_mae_std |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| workload (VM CPU utilisation) | LSTM | 2000 | 0.057 | 0.0353 | 64.6463 | 0.6805 | -5.6876 | 2.1073 | 0.0623 | 0.0233 | 0.0406 | 0.0084 |
| workload (VM CPU utilisation) | Persistence | 2000 | 0.0582 | 0.0302 | 69.752 | 0.6666 | -7.9627 | 0.0 | nan | nan | nan | nan |
| workload (VM CPU utilisation) | Linear regression | 2000 | 0.0539 | 0.0327 | 67.2432 | 0.7139 | 0.0 | 7.3754 | nan | nan | nan | nan |
| carbon intensity (gCO2/kWh) | GBR | 695 | 7.4321 | 5.4137 | 98.2569 | 0.9983 | -4.7533 | 24.864 | 8.0613 | 0.7009 | 5.923 | 0.5546 |
| carbon intensity (gCO2/kWh) | Persistence | 695 | 9.8916 | 6.8676 | 97.7888 | 0.997 | -39.4182 | 0.0 | nan | nan | nan | nan |
| carbon intensity (gCO2/kWh) | Seasonal naive (24 h) | 695 | 17.9395 | 13.0791 | 95.7888 | 0.9902 | -152.8505 | -81.3612 | nan | nan | nan | nan |
| carbon intensity (gCO2/kWh) | Linear regression | 695 | 7.0949 | 5.101 | 98.3576 | 0.9985 | 0.0 | 28.2734 | nan | nan | nan | nan |

Hybrid summary (mean over the two targets of the paper's model pair LSTM + GBR): accuracy 81.45 %, RMSE reduction vs. linear regression -5.22 % (paper claims 95.6 % and 18.3 %).
