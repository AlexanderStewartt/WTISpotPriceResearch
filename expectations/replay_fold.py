"""Refit one saved annual fold and check its predictions against the published run."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

HERE = Path(__file__).resolve().parent


def monthly(filename, index):
    return pd.read_csv(HERE / filename, index_col=index)


def replay(model_name, arm, year):
    plan = json.loads((HERE / "model-plan.json").read_text())
    spec = plan["specifications"][model_name]
    observed = monthly("monthly_observations.csv", "month")
    compact = monthly("../WTIModelResearch/experiments/us_changes_small/inputs.csv", "month")
    frame = observed.join(compact[compact.columns.difference(observed.columns)])
    if arm in {"flat_three_month", "packet_three_month", "best_effort_all"}:
        filename = "three_month_flat.csv" if arm == "flat_three_month" else "three_month_packet_adjusted.csv"
        frame = frame.join(monthly(filename, "asof_month").filter(regex="__h[12]$"))
    if arm == "best_effort_all":
        frame = frame.join(monthly("packet_model_features.csv", "asof_month"))

    is_level = spec["experiment"] == "A"
    required = ["wti_price"] if is_level else ["wti_price", "price_lag1", "price_change"]
    frame = frame.dropna(subset=required)
    years = frame.index.str[:4].astype(int)
    train, test = frame[years < year], frame[years == year]
    candidate = train[plan["candidate_features"][model_name][arm]]
    selected = candidate.columns[(candidate.count() >= plan["minimum_train_numeric"]) &
                                 (candidate.notna().mean() >= plan["minimum_coverage"])]
    model = XGBRegressor(**plan["xgb_common"], **spec["params"], random_state=plan["seed"])
    model.fit(train[selected], train["wti_price" if is_level else "price_change"])
    prediction = model.predict(test[selected])
    if not is_level:
        prediction = prediction + test.price_lag1.to_numpy()
    archive = monthly("predictions.csv", "month")
    saved = archive[(archive.model == model_name) & (archive.arm == arm)].loc[test.index]
    np.testing.assert_allclose(prediction, saved.prediction, atol=1e-5, rtol=0)
    print(f"{model_name} / {arm} / {year}: reproduced {len(saved)} monthly predictions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["A_price_level", "B_price_change", "B_small_changes"], default="B_price_change")
    parser.add_argument("--arm", choices=["previous", "expanded_current", "flat_three_month", "packet_three_month", "best_effort_all"], default="best_effort_all")
    parser.add_argument("--year", type=int, choices=range(2016, 2027), default=2026)
    args = parser.parse_args()
    replay(args.model, args.arm, args.year)
