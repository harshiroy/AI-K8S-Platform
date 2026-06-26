import argparse
import csv
import pickle
from pathlib import Path

try:
    import pandas as pd
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
except ModuleNotFoundError:
    pd = None
    IsolationForest = None
    StandardScaler = None


FEATURES = ["cpu", "memory", "pod_restarts", "latency_ms"]


def read_rows(path: str) -> list[dict[str, float]]:
    with Path(path).open(newline="") as file:
        return [
            {key: float(value) for key, value in row.items()}
            for row in csv.DictReader(file)
        ]


def train_simple_model(rows: list[dict[str, float]]) -> dict:
    """Small fallback model for systems where Pandas/Scikit-learn are unavailable."""
    stats = {}
    for feature in FEATURES:
        values = [row[feature] for row in rows]
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / len(values)
        stats[feature] = {"mean": mean, "std": variance ** 0.5 or 1.0}
    return {"type": "simple_zscore", "features": FEATURES, "stats": stats}


def simple_anomaly(row: dict[str, float], artifact: dict) -> int:
    score = 0.0
    for feature in artifact["features"]:
        stats = artifact["stats"][feature]
        score += abs((row[feature] - stats["mean"]) / stats["std"])
    return -1 if score / len(artifact["features"]) > 1.15 else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Train an anomaly detection model.")
    parser.add_argument("--input", default="metrics.csv", help="Training metrics CSV path.")
    parser.add_argument("--model", default="failure_model.pkl", help="Model output path.")
    parser.add_argument("--predictions", default="predicted.csv", help="Prediction CSV output path.")
    args = parser.parse_args()

    if pd is not None:
        df = pd.read_csv(args.input)
        scaler = StandardScaler()
        scaled_features = scaler.fit_transform(df[FEATURES])

        model = IsolationForest(contamination=0.12, random_state=42)
        df["anomaly"] = model.fit_predict(scaled_features)
        df["risk_level"] = df["anomaly"].map({1: "normal", -1: "high-risk"})

        artifact = {"type": "isolation_forest", "model": model, "scaler": scaler, "features": FEATURES}
        df.to_csv(args.predictions, index=False)
        counts = df["risk_level"].value_counts()
    else:
        rows = read_rows(args.input)
        artifact = train_simple_model(rows)
        for row in rows:
            row["anomaly"] = simple_anomaly(row, artifact)
            row["risk_level"] = "high-risk" if row["anomaly"] == -1 else "normal"
        with Path(args.predictions).open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        counts = {
            "normal": sum(1 for row in rows if row["risk_level"] == "normal"),
            "high-risk": sum(1 for row in rows if row["risk_level"] == "high-risk"),
        }

    with Path(args.model).open("wb") as file:
        pickle.dump(artifact, file)

    print(f"Model saved to {Path(args.model).resolve()}")
    print(f"Predictions saved to {Path(args.predictions).resolve()}")
    print(counts)


if __name__ == "__main__":
    main()
