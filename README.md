# Hourly Load Forecasting — Portfolio Demo

Can a random forest beat a forecast that simply repeats demand from one week ago? This standalone Python demo compares weekly persistence, a direct random forest, and a random forest that predicts a correction to persistence.

## Project context and my role

The Penn State team capstone compared hourly electricity-load forecasts and built an interactive historical replay to make differences between methods visible. Jiawei Xi coordinated the project, prepared data, organized experiments, integrated reports, and developed the interactive replay. The original course submission and the replay interface are not part of this repository. This is a new implementation of the evaluation idea, not the capstone's original code, report, or results.

## Run locally

Python 3.12 was used for verification.

```sh
python3 -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv/Scripts/Activate.ps1
python -m pip install -r requirements.txt
python -m unittest -v
python forecast.py --output daily_mae.csv
```

The default series is fully synthetic, created at runtime with a fixed seed. Its built-in trend makes weekly repetition a useful but imperfect comparison. Any improvement is a demonstration of the evaluation procedure, not evidence of performance on the power grid. See [example daily scores](examples/synthetic_daily_mae.csv).

## Evaluation protocol

- Each daily origin predicts the same 24 hour-ending demand observations for all three methods.
- Each forest trains on its preceding 28 days of usable targets, with a fixed three-hour data availability buffer. All 48-, 168-, and 336-hour demand lags used for prediction predate that cutoff.
- Fit and score in time order. Local calendar features come from interval start, not from shifting the actual UTC hour grid. The loader rejects incomplete, duplicate, and irregular history rather than filling it silently.
- Compare daily MAE in MW and count days that beat weekly persistence. The test suite checks that changing unavailable observations, including the targets, does not change that day's predictions.

## Try your own public data

The [EIA Hourly Electric Grid Monitor](https://www.eia.gov/electricity/gridmonitor/dashboard/electric_overview/US48/US48) offers downloadable EIA-930 data. Export **one** balancing authority's historical demand and normalize it to two columns: `hour_ending_utc,load_mw`. Use numeric MW and ascending, continuous, whole-hour timestamps with a UTC offset, e.g. `2025-01-01T01:00:00Z,12345`. Preserve the source's hour-ending convention. Use at least 50 complete days for the default seven evaluations; do not combine different authorities.

```sh
python forecast.py --input data/demand.csv --timezone America/New_York --days 7
```

The example results are synthetic; this repository bundles no real data and does not verify any publisher's historical release times, revisions, or as-issued forecasts. The three-hour buffer is an explicit assumption. The demo does not use weather or make a production or sponsor performance claim.

中文：这是独立编写的电力负荷预测作品集示例。它用合成数据演示如何按时间回测并对比上周同小时基线，不包含课程交件、合作方数据、团队内部记录或生产预测结果。
