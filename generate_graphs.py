#!/usr/bin/env python3
"""Generate Knapsack project graphs from the latest available benchmark CSVs.

Expected project layout:
    project_root/
      results/exhaustive/*.csv
      results/dynamic_programming/*.csv
      results/fractional/*.csv

Run from the project root:
    python generate_graphs.py

Graphs are recreated in graphs/generated/ each time the script runs.
"""

from pathlib import Path
import re
import sys
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
OUTPUT_DIR = ROOT / "graphs" / "generated"

# Recognize the algorithm names used in the C++ benchmark.
ALIASES = {
    "Recursive DFS": ["recursive dfs", "dfs recursive", "knapsackdfsrecursive"],
    "Iterative DFS": ["iterative dfs", "dfs iterative", "knapsackdfsiterative"],
    "BFS": ["bfs", "breadth first search", "breadth_first_search"],
    "Top Down": ["top down", "top-down", "top_down"],
    "Bottom Up": ["bottom up", "bottom-up", "bottom_up", "bottom up dp"],
    "Highest Value": ["highest value", "highest_value_first"],
    "Lowest Weight": ["lowest weight", "lowest_weight_first"],
    "Greedy Ratio": ["greedy ratio", "value weight ratio", "value/weight ratio", "value_weight_ratio"],
}

GROUPS = {
    "exhaustive": ["Recursive DFS", "Iterative DFS", "BFS"],
    "dynamic_programming": ["Top Down", "Bottom Up"],
    "fractional": ["Highest Value", "Lowest Weight", "Greedy Ratio"],
}


def canonical_algorithm(name):
    value = str(name).strip().lower()
    for canonical, aliases in ALIASES.items():
        if any(alias in value for alias in aliases):
            return canonical
    return str(name).strip()


def load_group(folder_name):
    folder = RESULTS_DIR / folder_name
    files = sorted(folder.rglob("*.csv")) if folder.exists() else []
    frames = []
    for path in files:
        try:
            df = pd.read_csv(path, on_bad_lines="skip")
        except Exception as exc:
            print(f"[WARNING] Could not read {path}: {exc}")
            continue
        if df.empty or "algorithm" not in df.columns:
            continue
        df["_source_file"] = str(path.relative_to(ROOT))
        frames.append(df)

    if not frames:
        return pd.DataFrame()

    data = pd.concat(frames, ignore_index=True, sort=False)
    required = ["algorithm", "instance_id", "n", "average_time_us"]
    missing = [col for col in required if col not in data.columns]
    if missing:
        print(f"[WARNING] {folder_name}: missing columns {missing}; skipping this group.")
        return pd.DataFrame()

    data["algorithm"] = data["algorithm"].map(canonical_algorithm)
    for col in ["n", "capacity", "average_time_us", "total_value", "total_weight"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    if "status" not in data.columns:
        data["status"] = "COMPLETED"
    data["status"] = data["status"].fillna("COMPLETED").astype(str).str.upper().str.strip()

    # If multiple exports contain the same algorithm/instance, keep the last copy
    # encountered. This allows rerunning the benchmark and replacing old exports.
    data = data.drop_duplicates(subset=["algorithm", "instance_id"], keep="last")
    return data


def available(data, names):
    return data[data["algorithm"].isin(names)].copy()


def save_plot(filename):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    path = OUTPUT_DIR / filename
    plt.savefig(path, dpi=220, bbox_inches="tight")
    plt.close()
    print(f"[SAVED] {path.relative_to(ROOT)}")


def plot_exhaustive(data):
    d = available(data, GROUPS["exhaustive"])
    if d.empty:
        print("[SKIP] No Exhaustive CSV data found.")
        return
    completed = d[d["status"] == "COMPLETED"].copy()
    if not completed.empty:
        summary = completed.groupby(["n", "algorithm"], as_index=False)["average_time_us"].mean()
        plt.figure(figsize=(10, 6))
        for alg in GROUPS["exhaustive"]:
            part = summary[summary.algorithm == alg]
            if not part.empty:
                # symlog retains zero/near-zero measurements while showing large ranges.
                plt.plot(part.n, part.average_time_us / 1000.0, marker="o", linewidth=2, label=alg)
        plt.yscale("symlog", linthresh=0.001)
        plt.xlabel("Number of items (n)")
        plt.ylabel("Mean execution time (ms, symlog scale)")
        plt.title("Exhaustive Search: Execution Time")
        plt.grid(True, which="both", alpha=0.3)
        plt.legend()
        save_plot("01_exhaustive_execution_time.png")

    # Timeout percentage per n and algorithm; NOT-RUN instances are not in the CSV.
    status = d.assign(is_timeout=(d.status == "TIMEOUT").astype(int))
    rates = status.groupby(["n", "algorithm"], as_index=False).agg(
        timeout_percent=("is_timeout", lambda x: 100.0 * x.mean()),
        tested_instances=("instance_id", "count"),
    )
    if not rates.empty:
        plt.figure(figsize=(10, 6))
        for alg in GROUPS["exhaustive"]:
            part = rates[rates.algorithm == alg]
            if not part.empty:
                plt.plot(part.n, part.timeout_percent, marker="o", linewidth=2, label=alg)
        plt.xlabel("Number of items (n)")
        plt.ylabel("Timed-out instances (%)")
        plt.ylim(-2, 102)
        plt.title("Exhaustive Search: Timeout Rate Among Tested Instances")
        plt.grid(True, alpha=0.3)
        plt.legend()
        save_plot("02_exhaustive_timeout_rate.png")


def plot_dp(data):
    d = available(data, GROUPS["dynamic_programming"])
    d = d[d.status == "COMPLETED"]
    if d.empty:
        print("[SKIP] No completed Dynamic Programming CSV data found.")
        return
    summary = d.groupby(["n", "algorithm"], as_index=False)["average_time_us"].mean()
    plt.figure(figsize=(10, 6))
    for alg in GROUPS["dynamic_programming"]:
        part = summary[summary.algorithm == alg]
        if not part.empty:
            plt.plot(part.n, part.average_time_us / 1000.0, marker="o", linewidth=2, label=alg)
    plt.yscale("log")
    plt.xlabel("Number of items (n)")
    plt.ylabel("Mean execution time (ms, log scale)")
    plt.title("Dynamic Programming: Top-Down vs Bottom-Up")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    save_plot("03_dynamic_programming_execution_time.png")

    if "capacity" in d.columns:
        plt.figure(figsize=(10, 6))
        for alg in GROUPS["dynamic_programming"]:
            part = d[d.algorithm == alg]
            if not part.empty:
                plt.scatter(part.capacity, part.average_time_us / 1000.0, s=12, alpha=0.35, label=alg)
        plt.yscale("log")
        plt.xlabel("Knapsack capacity (W)")
        plt.ylabel("Execution time (ms, log scale)")
        plt.title("Dynamic Programming: Execution Time vs Capacity")
        plt.grid(True, which="both", alpha=0.3)
        plt.legend()
        save_plot("04_dp_time_vs_capacity.png")


def plot_exhaustive_vs_dp(exhaustive, dp):
    ex = available(exhaustive, GROUPS["exhaustive"])
    dy = available(dp, GROUPS["dynamic_programming"])
    ex = ex[ex.status == "COMPLETED"]
    dy = dy[dy.status == "COMPLETED"]
    if ex.empty or dy.empty:
        print("[SKIP] Need completed Exhaustive and DP data for the matched comparison.")
        return

    both = pd.concat([ex, dy], ignore_index=True)
    pivot = both.pivot_table(index=["instance_id", "n"], columns="algorithm", values="average_time_us", aggfunc="mean")
    required = GROUPS["exhaustive"] + GROUPS["dynamic_programming"]
    if not all(name in pivot.columns for name in required):
        print("[SKIP] Not all five 0/1 algorithms are present for matched-instance comparison.")
        return
    matched = pivot.dropna(subset=required).reset_index()
    if matched.empty:
        print("[SKIP] No instances completed by all five 0/1 algorithms.")
        return
    summary = matched.groupby("n", as_index=False)[required].mean()
    plt.figure(figsize=(11, 6))
    for alg in required:
        plt.plot(summary.n, summary[alg] / 1000.0, marker="o", linewidth=2, label=alg)
    plt.yscale("log")
    plt.xlabel("Number of items (n)")
    plt.ylabel("Mean execution time on shared completed instances (ms, log scale)")
    plt.title("Exhaustive Search vs Dynamic Programming (Matched Instances)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    save_plot("05_exhaustive_vs_dp_matched.png")

    matched.to_csv(OUTPUT_DIR / "matched_0_1_instances.csv", index=False)
    print(f"[SAVED] {(OUTPUT_DIR / 'matched_0_1_instances.csv').relative_to(ROOT)}")


def plot_fractional(data):
    d = available(data, GROUPS["fractional"])
    d = d[d.status == "COMPLETED"].copy()
    if d.empty:
        print("[SKIP] No completed Fractional CSV data found.")
        return

    summary = d.groupby(["n", "algorithm"], as_index=False)["average_time_us"].mean()
    plt.figure(figsize=(10, 6))
    for alg in GROUPS["fractional"]:
        part = summary[summary.algorithm == alg]
        if not part.empty:
            plt.plot(part.n, part.average_time_us / 1000.0, marker="o", linewidth=2, label=alg)
    plt.yscale("log")
    plt.xlabel("Number of items (n)")
    plt.ylabel("Mean execution time (ms, log scale)")
    plt.title("Fractional Knapsack: Greedy Strategy Execution Time")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    save_plot("06_fractional_execution_time.png")

    if "total_value" not in d.columns:
        print("[SKIP] Fractional CSVs have no total_value column; cannot plot solution quality.")
        return
    values = d.pivot_table(index=["instance_id", "n"], columns="algorithm", values="total_value", aggfunc="mean")
    if not all(name in values.columns for name in GROUPS["fractional"]):
        print("[SKIP] Need all three fractional strategies on the same instances for quality comparison.")
        return
    values = values.dropna(subset=GROUPS["fractional"]).reset_index()
    if values.empty:
        print("[SKIP] No matched instances for fractional solution-quality comparison.")
        return

    # The ratio strategy is optimal for the classical fractional knapsack problem.
    # Show each strategy's percentage gap relative to the ratio result.
    denominator = values["Greedy Ratio"].replace(0, pd.NA)
    for alg in ["Highest Value", "Lowest Weight"]:
        values[alg + " gap (%)"] = 100.0 * (values["Greedy Ratio"] - values[alg]) / denominator
    values["Greedy Ratio gap (%)"] = 0.0
    gap_cols = ["Highest Value gap (%)", "Lowest Weight gap (%)", "Greedy Ratio gap (%)"]
    gap_summary = values.groupby("n", as_index=False)[gap_cols].mean()

    plt.figure(figsize=(10, 6))
    labels = {
        "Highest Value gap (%)": "Highest Value",
        "Lowest Weight gap (%)": "Lowest Weight",
        "Greedy Ratio gap (%)": "Greedy Ratio",
    }
    for col in gap_cols:
        plt.plot(gap_summary.n, gap_summary[col], marker="o", linewidth=2, label=labels[col])
    plt.axhline(0, linewidth=1)
    plt.xlabel("Number of items (n)")
    plt.ylabel("Mean value gap relative to Greedy Ratio (%)")
    plt.title("Fractional Knapsack: Solution-Quality Gap")
    plt.grid(True, alpha=0.3)
    plt.legend()
    save_plot("07_fractional_solution_quality_gap.png")
    values.to_csv(OUTPUT_DIR / "fractional_solution_quality_by_instance.csv", index=False)


def main():
    print("Loading benchmark CSV files...")
    exhaustive = load_group("exhaustive")
    dp = load_group("dynamic_programming")
    fractional = load_group("fractional")

    print(f"Exhaustive rows: {len(exhaustive)}")
    print(f"Dynamic Programming rows: {len(dp)}")
    print(f"Fractional rows: {len(fractional)}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plot_exhaustive(exhaustive)
    plot_dp(dp)
    plot_exhaustive_vs_dp(exhaustive, dp)
    plot_fractional(fractional)

    print("\nFinished. Re-run this script whenever new benchmark CSV results are available.")
    print(f"Output folder: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
