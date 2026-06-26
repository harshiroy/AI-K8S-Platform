import argparse
import csv
import random
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
except ModuleNotFoundError:
    np = None
    pd = None


def poisson_restart_count() -> int:
    """Return realistic restart counts with or without NumPy installed."""
    if np is not None:
        return int(np.random.poisson(0.2))
    return random.choices([0, 1, 2, 3], weights=[82, 13, 4, 1], k=1)[0]


def generate_sample_metrics(rows: int) -> list[dict[str, int]]:
    """Create realistic training data for local final-year project demos."""
    data = []

    for _ in range(rows):
        cpu = random.randint(8, 95)
        memory = random.randint(20, 92)
        restarts = poisson_restart_count()
        latency_ms = random.randint(40, 900)

        failure = int(
            cpu > 80
            or memory > 85
            or restarts >= 2
            or (cpu > 70 and latency_ms > 650)
        )

        data.append(
            {
                "cpu": cpu,
                "memory": memory,
                "pod_restarts": restarts,
                "latency_ms": latency_ms,
                "failure": failure,
            }
        )

    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect or simulate Kubernetes metrics.")
    parser.add_argument("--rows", type=int, default=250, help="Number of metric rows to generate.")
    parser.add_argument("--output", default="metrics.csv", help="Output CSV path.")
    args = parser.parse_args()

    rows = generate_sample_metrics(args.rows)
    output_path = Path(args.output)

    if pd is not None:
        df = pd.DataFrame(rows)
        df.to_csv(output_path, index=False)
        preview = df.head()
    else:
        with output_path.open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        preview = rows[:5]

    print(f"Metrics saved to {output_path.resolve()}")
    print(preview)


if __name__ == "__main__":
    main()
