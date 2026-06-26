import argparse
import csv
import pickle
from pathlib import Path

try:
    import pandas as pd
except ModuleNotFoundError:
    pd = None


def value(row, key: str) -> float:
    return float(row[key])


def recommendation(row) -> str:
    """Convert an anomaly result into an operational action."""
    if int(row["anomaly"]) == -1 and value(row, "cpu") > 75:
        return "Scale deployment before CPU saturation"
    if int(row["anomaly"]) == -1 and value(row, "memory") > 80:
        return "Investigate memory pressure and consider increasing limits"
    if int(row["anomaly"]) == -1 and value(row, "pod_restarts") >= 2:
        return "Check application logs and restart history"
    if int(row["anomaly"]) == -1:
        return "Monitor closely and prepare recovery action"
    return "No action required"


def simple_anomaly(row: dict[str, str], artifact: dict) -> int:
    score = 0.0
    for feature in artifact["features"]:
        stats = artifact["stats"][feature]
        score += abs((float(row[feature]) - stats["mean"]) / stats["std"])
    return -1 if score / len(artifact["features"]) > 1.15 else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict Kubernetes failure risk.")
    parser.add_argument("--model", default="failure_model.pkl", help="Trained model path.")
    parser.add_argument("--input", default="metrics.csv", help="Metrics CSV path.")
    args = parser.parse_args()

    with Path(args.model).open("rb") as file:
        artifact = pickle.load(file)

    if artifact.get("type") == "isolation_forest" and pd is not None:
        df = pd.read_csv(args.input)
        features = artifact["features"]
        scaled_features = artifact["scaler"].transform(df[features])
        df["anomaly"] = artifact["model"].predict(scaled_features)
        df["risk_level"] = df["anomaly"].map({1: "normal", -1: "high-risk"})
        df["recommended_action"] = df.apply(recommendation, axis=1)

        high_risk = df[df["risk_level"] == "high-risk"]
        print("Predicted high-risk Kubernetes states:")
        print(high_risk.head(10).to_string(index=False))

        if high_risk.empty:
            print("No failure risk detected.")
        else:
            print(f"Total high-risk records: {len(high_risk)}")
    else:
        with Path(args.input).open(newline="") as file:
            rows = list(csv.DictReader(file))
        for row in rows:
            row["anomaly"] = simple_anomaly(row, artifact)
            row["risk_level"] = "high-risk" if row["anomaly"] == -1 else "normal"
            row["recommended_action"] = recommendation(row)

        high_risk = [row for row in rows if row["risk_level"] == "high-risk"]
        print("Predicted high-risk Kubernetes states:")
        for row in high_risk[:10]:
            print(row)
        if not high_risk:
            print("No failure risk detected.")
        else:
            print(f"Total high-risk records: {len(high_risk)}")


if __name__ == "__main__":
    main()
