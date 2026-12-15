"""Reproducible historical backtest for hourly, UTC hour-ending load."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
from math import isfinite, pi, sin
from pathlib import Path
from random import Random
from statistics import mean
from zoneinfo import ZoneInfo

HOUR = timedelta(hours=1)
LAGS = (48, 168, 336)
METHODS = ("weekly", "direct_rf", "residual_rf")
TRAIN_DAYS = 28
FIRST_ORIGIN = 24 * 43

def synthetic():
    rng = Random(42)
    start = datetime(2025, 1, 1, 1, tzinfo=timezone.utc)
    rows = []
    for i in range(24 * 64):
        day, hour = divmod(i, 24)
        load = (1000 + 15 * day + 130 * sin((hour - 8) * pi / 12)
                - 65 * ((day + 2) % 7 >= 5) + rng.gauss(0, 17))
        rows.append((start + i * HOUR, load))
    return rows

def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["hour_ending_utc", "load_mw"]:
            raise ValueError("Expected hour_ending_utc,load_mw")
        return [(datetime.fromisoformat(row["hour_ending_utc"].replace("Z", "+00:00")),
                 float(row["load_mw"])) for row in reader]

def validate(rows):
    for i, (stamp, load) in enumerate(rows):
        if stamp.utcoffset() != timedelta(0) or stamp != stamp.replace(
            minute=0, second=0, microsecond=0
        ):
            raise ValueError("Use whole-hour UTC timestamps including an offset")
        if not isfinite(load) or load < 0:
            raise ValueError("Demand must be finite and nonnegative")
        if i and stamp - rows[i - 1][0] != HOUR:
            raise ValueError("Data must be sorted and strictly contiguous, without duplicates")

def features(rows, i, zone):
    start = (rows[i][0] - HOUR).astimezone(zone)
    return [*(rows[i - lag][1] for lag in LAGS), start.hour, start.weekday()]

def forecast_day(rows, first, zone):
    from sklearn.ensemble import RandomForestRegressor

    if first < FIRST_ORIGIN or first + 24 > len(rows):
        raise ValueError("Insufficient history or incomplete target day")
    # Index first-1 is the issue time. Three recent hours are withheld.
    train_end = first - 3
    train = range(train_end - 24 * TRAIN_DAYS, train_end)
    test = range(first, first + 24)
    assert test[-1] - min(LAGS) < train_end
    x_train = [features(rows, i, zone) for i in train]
    y_train = [rows[i][1] for i in train]
    x_test = [features(rows, i, zone) for i in test]
    weekly = [rows[i - 168][1] for i in test]
    direct = RandomForestRegressor(n_estimators=80, max_depth=8, min_samples_leaf=4,
                                   random_state=42, n_jobs=1)
    residual = RandomForestRegressor(**direct.get_params())
    direct.fit(x_train, y_train)
    residual.fit(x_train, [y - rows[i - 168][1] for i, y in zip(train, y_train)])
    return dict(weekly=weekly, direct_rf=direct.predict(x_test).tolist(),
                residual_rf=[base + correction
                             for base, correction in zip(weekly, residual.predict(x_test))])

def mae(actual, prediction):
    return mean(abs(a - p) for a, p in zip(actual, prediction, strict=True))

def backtest(rows, zone, days):
    validate(rows)
    available = [i for i in range(FIRST_ORIGIN, len(rows)-23)
                 if (rows[i][0] - HOUR).hour == 0]
    if len(available) < days:
        raise ValueError(f"Need {days} complete UTC target days after warm-up")
    scores = []
    for first in available[-days:]:
        prediction = forecast_day(rows, first, zone)
        actual = [y for _, y in rows[first:first+24]]
        origin = (rows[first][0] - HOUR).date().isoformat()
        scores.append([origin, *(mae(actual, prediction[m]) for m in METHODS)])
    return scores

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Optional normalized hourly load CSV")
    parser.add_argument("--timezone", default="America/New_York")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--output", type=Path, help="Write daily MAE CSV")
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be positive")
    rows = load_csv(args.input) if args.input else synthetic()
    scores = backtest(rows, ZoneInfo(args.timezone), args.days)
    if args.output:
        with args.output.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["origin_utc", *METHODS])
            writer.writerows([[d, *(f"{x:.4f}" for x in values)] for d, *values in scores])
    print(f"{'Historical CSV' if args.input else 'Synthetic only'} | {len(scores)} UTC origins")
    for j, name in enumerate(METHODS, 1):
        print(f"{name:12} mean daily MAE = {mean(row[j] for row in scores):9.2f} MW"
              f" | wins vs weekly: {sum(row[j] < row[1] for row in scores)}/{len(scores)}")

if __name__ == "__main__":
    main()
