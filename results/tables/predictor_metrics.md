# Predictor metrics (held-out 20 % test splits)

Accuracy = 100·(1 − Σ|e|/Σ|y|) (our definition, A-16). RMSE reductions are relative to the named baseline on the same test rows.

| target | model | n | rmse | mae | accuracy_pct | r2 | rmse_reduction_vs_linear_pct | rmse_reduction_vs_persistence_pct | cv_rmse_mean | cv_rmse_std | cv_mae_mean | cv_mae_std |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| workload (VM CPU utilisation) | LSTM | 2000 | 0.1383 | 0.086 | 70.6069 | 0.5861 | -0.4973 | 6.7788 | 0.1722 | 0.0154 | 0.1076 | 0.0137 |
| workload (VM CPU utilisation) | Persistence | 2000 | 0.1483 | 0.0764 | 73.9018 | 0.5238 | -7.8052 | 0.0 | nan | nan | nan | nan |
| workload (VM CPU utilisation) | Linear regression | 2000 | 0.1376 | 0.0867 | 70.3788 | 0.5902 | 0.0 | 7.2401 | nan | nan | nan | nan |
| carbon intensity (gCO2/kWh) | GBR | 695 | 16.2844 | 11.4023 | 96.6976 | 0.9965 | -2.671 | 45.0611 | 19.9558 | 5.6784 | 12.5183 | 3.5561 |
| carbon intensity (gCO2/kWh) | Persistence | 695 | 29.6408 | 17.2892 | 94.9925 | 0.9885 | -86.8819 | 0.0 | nan | nan | nan | nan |
| carbon intensity (gCO2/kWh) | Linear regression | 695 | 15.8607 | 10.8865 | 96.8469 | 0.9967 | 0.0 | 46.4903 | nan | nan | nan | nan |

Hybrid summary (mean over the two targets of the paper's model pair LSTM + GBR): accuracy 83.65 %, RMSE reduction vs. linear regression -1.58 % (paper claims 95.6 % and 18.3 %).
