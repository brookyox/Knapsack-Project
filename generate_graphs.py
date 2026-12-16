#!/usr/bin/env python3
"""Generate timing, timeout, solution-quality, and memory graphs for the Knapsack project.

Expected project layout:
    project_root/
      generate_graphs.py
      results/
        exhaustive/
        dynamic_programming/
        fractional/

Run from the project root:
    py generate_graphs.py

Timing graphs are built from normal CSV files.
Memory graphs are built only from files whose names end with "memory.csv".
All graphs are saved in graphs/generated/.
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


# --------------------------------------------------
# Paths and configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
OUTPUT_DIR = ROOT / "graphs" / "generated"
MEMORY_OUTPUT_DIR = OUTPUT_DIR / "memory"


# Recognize the algorithm names used in the C++ benchmark.
ALIASES = {
    "Recursive DFS": ["recursive dfs", "dfs recursive", "knapsackdfsrecursive"],
    "Iterative DFS": ["iterative dfs", "dfs iterative", "knapsackdfsiterative"],
    "BFS": ["bfs", "breadth first search", "breadth_first_search"],
    "Top Down": ["top down", "top-down", "top_down"],
    "Bottom Up": ["bottom up", "bottom-up", "bottom_up", "bottom up dp"],
    "Highest Value": ["highest value", "highest_value_first"],
    "Lowest Weight": ["lowest weight", "lowest_weight_first"],
    "Greedy Ratio": [
        "greedy ratio",
        "value weight ratio",
        "value/weight ratio",
        "value_weight_ratio",
    ],
}

GROUPS = {
    "exhaustive": ["Recursive DFS", "Iterative DFS", "BFS"],
    "dynamic_programming": ["Top Down", "Bottom Up"],
    "fractional": ["Highest Value", "Lowest Weight", "Greedy Ratio"],
}

# These columns are expected in the memory benchmark CSV files.
# They represent the difference between the measured peak and baseline.
MEMORY_METRICS = {
    "additional_peak_memory_mb": "Additional Peak Working Set (MB)",
    "additional_private_mb": "Additional Peak Private Memory (MB)",
}


# --------------------------------------------------
# Common helpers
# --------------------------------------------------

def canonical_algorithm(name):
    """Convert different algorithm labels into one standard name."""
    value = str(name).strip().lower()

    for canonical, aliases in ALIASES.items():
        if any(alias in value for alias in aliases):
            return canonical

    return str(name).strip()


def available(data, names):
    """Keep only the requested algorithms."""
    if data.empty or "algorithm" not in data.columns:
        return pd.DataFrame()

    return data[data["algorithm"].isin(names)].copy()


def save_plot(filename, output_directory=OUTPUT_DIR):
    """Save the current Matplotlib figure."""
    output_directory.mkdir(parents=True, exist_ok=True)

    plt.tight_layout()

    path = output_directory / filename
    plt.savefig(path, dpi=220, bbox_inches="tight")
    plt.close()

    print(f"[SAVED] {path.relative_to(ROOT)}")


# --------------------------------------------------
# Load normal benchmark CSV files (timing/results)
# --------------------------------------------------

def load_group(folder_name):
    """Load normal CSV files, excluding files ending in 'memory.csv'."""
    folder = RESULTS_DIR / folder_name

    files = sorted(
        path
        for path in folder.rglob("*.csv")
        if not path.name.lower().endswith("memory.csv")
    ) if folder.exists() else []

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
        print(
            f"[WARNING] {folder_name}: missing columns {missing}; "
            "skipping this group."
        )
        return pd.DataFrame()

    data["algorithm"] = data["algorithm"].map(canonical_algorithm)

    for col in ["n", "capacity", "average_time_us", "total_value", "total_weight"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    if "status" not in data.columns:
        data["status"] = "COMPLETED"

    data["status"] = (
        data["status"]
        .fillna("COMPLETED")
        .astype(str)
        .str.upper()
        .str.strip()
    )

    # Keep the last copy if an algorithm/instance occurs in multiple exports.
    data = data.drop_duplicates(
        subset=["algorithm", "instance_id"],
        keep="last",
    )

    return data


# --------------------------------------------------
# Exhaustive Search graphs
# --------------------------------------------------

def plot_exhaustive(data):
    d = available(data, GROUPS["exhaustive"])

    if d.empty:
        print("[SKIP] No Exhaustive CSV data found.")
        return

    completed = d[d["status"] == "COMPLETED"].copy()

    # 1. Execution time versus number of items.
    if not completed.empty:
        summary = (
            completed
            .groupby(["n", "algorithm"], as_index=False)["average_time_us"]
            .mean()
        )

        plt.figure(figsize=(10, 6))

        for alg in GROUPS["exhaustive"]:
            part = summary[summary["algorithm"] == alg]

            if not part.empty:
                plt.plot(
                    part["n"],
                    part["average_time_us"] / 1000.0,
                    marker="o",
                    linewidth=2,
                    label=alg,
                )

        plt.yscale("symlog", linthresh=0.001)
        plt.xlabel("Number of items (n)")
        plt.ylabel("Mean execution time (ms, symlog scale)")
        plt.title("Exhaustive Search: Execution Time")
        plt.grid(True, which="both", alpha=0.3)
        plt.legend()

        save_plot("01_exhaustive_execution_time.png")

    # 2. Timeout percentage among instances that were actually tested.
    status = d.assign(
        is_timeout=(d["status"] == "TIMEOUT").astype(int)
    )

    rates = (
        status
        .groupby(["n", "algorithm"], as_index=False)
        .agg(
            timeout_percent=("is_timeout", lambda x: 100.0 * x.mean()),
            tested_instances=("instance_id", "count"),
        )
    )

    if not rates.empty:
        plt.figure(figsize=(10, 6))

        for alg in GROUPS["exhaustive"]:
            part = rates[rates["algorithm"] == alg]

            if not part.empty:
                plt.plot(
                    part["n"],
                    part["timeout_percent"],
                    marker="o",
                    linewidth=2,
                    label=alg,
                )

        plt.xlabel("Number of items (n)")
        plt.ylabel("Timed-out instances (%)")
        plt.ylim(-2, 102)
        plt.title("Exhaustive Search: Timeout Rate Among Tested Instances")
        plt.grid(True, alpha=0.3)
        plt.legend()

        save_plot("02_exhaustive_timeout_rate.png")




# --------------------------------------------------
# Exhaustive Search: solution correctness comparison
# and largest solvable instance analysis
# --------------------------------------------------

def analyze_exhaustive_solutions(data):
    """
    Compare the objective values returned by the three exhaustive algorithms.

    Only instances completed by all three algorithms are used for the
    correctness comparison. Timeout rows are excluded from that comparison.
    """
    algorithms = GROUPS["exhaustive"]
    d = available(data, algorithms).copy()

    required = ["instance_id", "n", "total_value", "status"]
    missing = [col for col in required if col not in d.columns]

    if missing:
        print(
            "[SKIP] Exhaustive solution comparison: "
            f"missing columns {missing}."
        )
        return

    d["total_value"] = pd.to_numeric(d["total_value"], errors="coerce")

    # Build one row per instance, with one value/status column per algorithm.
    values = d.pivot_table(
        index=["instance_id", "n"],
        columns="algorithm",
        values="total_value",
        aggfunc="first",
    )

    statuses = d.pivot_table(
        index=["instance_id", "n"],
        columns="algorithm",
        values="status",
        aggfunc="first",
    )

    # Ensure all expected algorithm columns exist, even if an algorithm
    # has not yet produced results for some sizes.
    for algorithm in algorithms:
        if algorithm not in values.columns:
            values[algorithm] = pd.NA
        if algorithm not in statuses.columns:
            statuses[algorithm] = pd.NA

    values = values[algorithms]
    statuses = statuses[algorithms]

    report = values.copy()
    for algorithm in algorithms:
        report[algorithm + " status"] = statuses[algorithm]

    completed_by_all = statuses.eq("COMPLETED").all(axis=1)
    has_all_values = values.notna().all(axis=1)
    comparable = completed_by_all & has_all_values

    report["comparison_status"] = "NOT COMPARABLE"
    report["same_optimal_value"] = pd.NA

    if comparable.any():
        equal_values = values.loc[comparable].nunique(axis=1).eq(1)
        report.loc[comparable, "comparison_status"] = "MATCH"
        report.loc[comparable & ~equal_values.reindex(report.index, fill_value=False),
                   "comparison_status"] = "MISMATCH"
        report.loc[comparable, "same_optimal_value"] = equal_values.astype(bool)

    report = report.reset_index()

    # Add family and capacity information where available.
    metadata_columns = [
        col for col in ["instance_id", "family", "capacity"]
        if col in d.columns
    ]
    if "family" in metadata_columns or "capacity" in metadata_columns:
        metadata = d[metadata_columns].drop_duplicates("instance_id")
        report = report.merge(metadata, on="instance_id", how="left")

    # Keep useful columns at the front.
    front = [
        col for col in [
            "instance_id", "family", "n", "capacity",
            "Recursive DFS", "Recursive DFS status",
            "Iterative DFS", "Iterative DFS status",
            "BFS", "BFS status",
            "comparison_status", "same_optimal_value",
        ]
        if col in report.columns
    ]
    report = report[front + [c for c in report.columns if c not in front]]

    comparison_path = OUTPUT_DIR / "08_exhaustive_solution_comparison.csv"
    report.to_csv(comparison_path, index=False)
    print(f"[SAVED] {comparison_path.relative_to(ROOT)}")

    # Overall correctness summary, based only on instances completed by all.
    comparable_report = report[report["comparison_status"].isin(["MATCH", "MISMATCH"])]
    matched_count = int((comparable_report["comparison_status"] == "MATCH").sum())
    mismatch_count = int((comparable_report["comparison_status"] == "MISMATCH").sum())
    comparable_count = len(comparable_report)

    summary = pd.DataFrame([{
        "instances_completed_by_all_three": comparable_count,
        "all_three_returned_same_value": matched_count,
        "instances_with_different_values": mismatch_count,
        "agreement_percent": (
            100.0 * matched_count / comparable_count
            if comparable_count else float("nan")
        ),
    }])

    summary_path = OUTPUT_DIR / "09_exhaustive_solution_comparison_summary.csv"
    summary.to_csv(summary_path, index=False)
    print(f"[SAVED] {summary_path.relative_to(ROOT)}")

    # Agreement percentage by n, useful for seeing whether discrepancies
    # appear only at particular problem sizes.
    if comparable_count:
        agreement = (
            comparable_report
            .groupby("n", as_index=False)
            .agg(
                comparable_instances=("instance_id", "count"),
                agreement_percent=(
                    "same_optimal_value",
                    lambda x: 100.0 * pd.Series(x).astype(bool).mean()
                ),
            )
        )

        plt.figure(figsize=(10, 6))
        plt.plot(
            agreement["n"],
            agreement["agreement_percent"],
            marker="o",
            linewidth=2,
        )
        plt.xlabel("Number of items (n)")
        plt.ylabel("Instances where all three values agree (%)")
        plt.ylim(-2, 102)
        plt.title("Exhaustive Search: Solution Value Agreement")
        plt.grid(True, alpha=0.3)
        save_plot("09_exhaustive_solution_agreement.png")

        agreement.to_csv(
            OUTPUT_DIR / "09_exhaustive_solution_agreement_by_n.csv",
            index=False,
        )
        print(
            "[SAVED] "
            f"{(OUTPUT_DIR / '09_exhaustive_solution_agreement_by_n.csv').relative_to(ROOT)}"
        )

    print(
        "Exhaustive solution comparison: "
        f"{matched_count} MATCH, {mismatch_count} MISMATCH, "
        f"{len(report) - comparable_count} NOT COMPARABLE."
    )


def analyze_exhaustive_completion(data):
    """
    Calculate completion rate for each algorithm and n.

    Largest fully completed size means the largest n for which every
    recorded instance at that size completed. Largest partially completed
    size means the largest n with at least one completed instance.
    """
    algorithms = GROUPS["exhaustive"]
    d = available(data, algorithms).copy()

    if d.empty or not {"n", "instance_id", "status"}.issubset(d.columns):
        print("[SKIP] Cannot calculate exhaustive completion rates.")
        return

    d["n"] = pd.to_numeric(d["n"], errors="coerce")
    d = d.dropna(subset=["n"])
    d["is_completed"] = (d["status"] == "COMPLETED").astype(int)
    d["is_timeout"] = (d["status"] == "TIMEOUT").astype(int)

    rates = (
        d.groupby(["n", "algorithm"], as_index=False)
        .agg(
            tested_instances=("instance_id", "nunique"),
            completed_instances=("is_completed", "sum"),
            timeout_instances=("is_timeout", "sum"),
        )
    )

    rates["completion_rate_percent"] = (
        100.0 * rates["completed_instances"] / rates["tested_instances"]
    )

    rates_path = OUTPUT_DIR / "10_exhaustive_completion_rates.csv"
    rates.to_csv(rates_path, index=False)
    print(f"[SAVED] {rates_path.relative_to(ROOT)}")

    # Completion-rate graph.
    plt.figure(figsize=(10, 6))

    for algorithm in algorithms:
        part = rates[rates["algorithm"] == algorithm].sort_values("n")

        if not part.empty:
            plt.plot(
                part["n"],
                part["completion_rate_percent"],
                marker="o",
                linewidth=2,
                label=algorithm,
            )

    plt.xlabel("Number of items (n)")
    plt.ylabel("Completed instances (%)")
    plt.ylim(-2, 102)
    plt.title("Exhaustive Search: Completion Rate by Problem Size")
    plt.grid(True, alpha=0.3)
    plt.legend()
    save_plot("10_exhaustive_completion_rate.png")

    # Summarize the largest fully and partially solved sizes.
    maximum_rows = []

    for algorithm in algorithms:
        part = rates[rates["algorithm"] == algorithm].copy()

        fully_completed = part[part["completion_rate_percent"] == 100.0]
        at_least_one = part[part["completed_instances"] > 0]

        maximum_rows.append({
            "algorithm": algorithm,
            "largest_n_with_100_percent_completion": (
                int(fully_completed["n"].max())
                if not fully_completed.empty else None
            ),
            "largest_n_with_at_least_one_completion": (
                int(at_least_one["n"].max())
                if not at_least_one.empty else None
            ),
            "total_tested_instances": int(part["tested_instances"].sum()),
            "total_completed_instances": int(part["completed_instances"].sum()),
            "total_timeouts": int(part["timeout_instances"].sum()),
        })

    maximum = pd.DataFrame(maximum_rows)
    maximum_path = OUTPUT_DIR / "11_exhaustive_largest_solvable_sizes.csv"
    maximum.to_csv(maximum_path, index=False)
    print(f"[SAVED] {maximum_path.relative_to(ROOT)}")

    print("\nLargest Exhaustive Search sizes:")
    print(maximum.to_string(index=False))



# --------------------------------------------------
# Dynamic Programming graphs
# --------------------------------------------------

def plot_dp(data):
    d = available(data, GROUPS["dynamic_programming"])
    d = d[d["status"] == "COMPLETED"].copy()

    if d.empty:
        print("[SKIP] No completed Dynamic Programming CSV data found.")
        return

    # 3. Execution time versus number of items.
    summary = (
        d.groupby(["n", "algorithm"], as_index=False)["average_time_us"]
        .mean()
    )

    plt.figure(figsize=(10, 6))

    for alg in GROUPS["dynamic_programming"]:
        part = summary[summary["algorithm"] == alg]

        if not part.empty:
            plt.plot(
                part["n"],
                part["average_time_us"] / 1000.0,
                marker="o",
                linewidth=2,
                label=alg,
            )

    plt.yscale("log")
    plt.xlabel("Number of items (n)")
    plt.ylabel("Mean execution time (ms, log scale)")
    plt.title("Dynamic Programming: Top-Down vs Bottom-Up")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()

    save_plot("03_dynamic_programming_execution_time.png")

    # 4. Execution time versus knapsack capacity.
    if "capacity" in d.columns:
        plt.figure(figsize=(10, 6))

        for alg in GROUPS["dynamic_programming"]:
            part = d[d["algorithm"] == alg]

            if not part.empty:
                plt.scatter(
                    part["capacity"],
                    part["average_time_us"] / 1000.0,
                    s=12,
                    alpha=0.35,
                    label=alg,
                )

        plt.yscale("log")
        plt.xlabel("Knapsack capacity (W)")
        plt.ylabel("Execution time (ms, log scale)")
        plt.title("Dynamic Programming: Execution Time vs Capacity")
        plt.grid(True, which="both", alpha=0.3)
        plt.legend()

        save_plot("04_dp_time_vs_capacity.png")


# --------------------------------------------------
# Exhaustive Search versus Dynamic Programming
# --------------------------------------------------

def plot_exhaustive_vs_dp(exhaustive, dp):
    ex = available(exhaustive, GROUPS["exhaustive"])
    dy = available(dp, GROUPS["dynamic_programming"])

    if not ex.empty:
        ex = ex[ex["status"] == "COMPLETED"]

    if not dy.empty:
        dy = dy[dy["status"] == "COMPLETED"]

    if ex.empty or dy.empty:
        print(
            "[SKIP] Need completed Exhaustive and DP data "
            "for the matched comparison."
        )
        return

    both = pd.concat([ex, dy], ignore_index=True)

    pivot = both.pivot_table(
        index=["instance_id", "n"],
        columns="algorithm",
        values="average_time_us",
        aggfunc="mean",
    )

    required = GROUPS["exhaustive"] + GROUPS["dynamic_programming"]

    if not all(name in pivot.columns for name in required):
        print(
            "[SKIP] Not all five 0/1 algorithms are present "
            "for matched-instance comparison."
        )
        return

    matched = pivot.dropna(subset=required).reset_index()

    if matched.empty:
        print("[SKIP] No instances completed by all five 0/1 algorithms.")
        return

    summary = matched.groupby("n", as_index=False)[required].mean()

    # 5. Compare all five algorithms on the same completed instances.
    plt.figure(figsize=(11, 6))

    for alg in required:
        plt.plot(
            summary["n"],
            summary[alg] / 1000.0,
            marker="o",
            linewidth=2,
            label=alg,
        )

    plt.yscale("log")
    plt.xlabel("Number of items (n)")
    plt.ylabel(
        "Mean execution time on shared completed instances "
        "(ms, log scale)"
    )
    plt.title(
        "Exhaustive Search vs Dynamic Programming "
        "(Matched Instances)"
    )
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()

    save_plot("05_exhaustive_vs_dp_matched.png")

    matched.to_csv(
        OUTPUT_DIR / "matched_0_1_instances.csv",
        index=False,
    )
    print(
        f"[SAVED] "
        f"{(OUTPUT_DIR / 'matched_0_1_instances.csv').relative_to(ROOT)}"
    )


# --------------------------------------------------
# Fractional Knapsack graphs
# --------------------------------------------------

def plot_fractional(data):
    d = available(data, GROUPS["fractional"])
    d = d[d["status"] == "COMPLETED"].copy()

    if d.empty:
        print("[SKIP] No completed Fractional CSV data found.")
        return

    # 6. Execution time versus number of items.
    summary = (
        d.groupby(["n", "algorithm"], as_index=False)["average_time_us"]
        .mean()
    )

    plt.figure(figsize=(10, 6))

    for alg in GROUPS["fractional"]:
        part = summary[summary["algorithm"] == alg]

        if not part.empty:
            plt.plot(
                part["n"],
                part["average_time_us"] / 1000.0,
                marker="o",
                linewidth=2,
                label=alg,
            )

    plt.yscale("log")
    plt.xlabel("Number of items (n)")
    plt.ylabel("Mean execution time (ms, log scale)")
    plt.title("Fractional Knapsack: Greedy Strategy Execution Time")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()

    save_plot("06_fractional_execution_time.png")

    # 7. Solution-quality gap relative to Greedy Ratio.
    if "total_value" not in d.columns:
        print(
            "[SKIP] Fractional CSVs have no total_value column; "
            "cannot plot solution quality."
        )
        return

    values = d.pivot_table(
        index=["instance_id", "n"],
        columns="algorithm",
        values="total_value",
        aggfunc="mean",
    )

    if not all(name in values.columns for name in GROUPS["fractional"]):
        print(
            "[SKIP] Need all three fractional strategies on the same "
            "instances for quality comparison."
        )
        return

    values = values.dropna(subset=GROUPS["fractional"]).reset_index()

    if values.empty:
        print("[SKIP] No matched instances for fractional solution-quality comparison.")
        return

    # Greedy Ratio is optimal for the classical fractional knapsack problem.
    denominator = values["Greedy Ratio"].replace(0, float("nan"))

    for alg in ["Highest Value", "Lowest Weight"]:
        values[alg + " gap (%)"] = (
            100.0
            * (values["Greedy Ratio"] - values[alg])
            / denominator
        )

    values["Greedy Ratio gap (%)"] = 0.0

    gap_cols = [
        "Highest Value gap (%)",
        "Lowest Weight gap (%)",
        "Greedy Ratio gap (%)",
    ]

    gap_summary = values.groupby("n", as_index=False)[gap_cols].mean()
    # Save mean solution-quality gap by problem size.
    gap_summary_path = OUTPUT_DIR / "fractional_solution_quality_gap_by_n.csv"

    gap_summary.to_csv(
        gap_summary_path,
        index=False,
        float_format="%.4f"
    )

    print(f"[SAVED] {gap_summary_path.relative_to(ROOT)}")
    print("\nFractional solution-quality gap by n:")
    print(gap_summary.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

    plt.figure(figsize=(10, 6))

    labels = {
        "Highest Value gap (%)": "Highest Value",
        "Lowest Weight gap (%)": "Lowest Weight",
        "Greedy Ratio gap (%)": "Greedy Ratio",
    }

    for col in gap_cols:
        plt.plot(
            gap_summary["n"],
            gap_summary[col],
            marker="o",
            linewidth=2,
            label=labels[col],
        )

    plt.axhline(0, linewidth=1)
    plt.xlabel("Number of items (n)")
    plt.ylabel("Mean value gap relative to Greedy Ratio (%)")
    plt.title("Fractional Knapsack: Solution-Quality Gap")
    plt.grid(True, alpha=0.3)
    plt.legend()

    save_plot("07_fractional_solution_quality_gap.png")

    values.to_csv(
        OUTPUT_DIR / "fractional_solution_quality_by_instance.csv",
        index=False,
    )
    print(
        f"[SAVED] "
        f"{(OUTPUT_DIR / 'fractional_solution_quality_by_instance.csv').relative_to(ROOT)}"
    )


# --------------------------------------------------
# Load memory benchmark CSV files
# --------------------------------------------------

def load_memory_group(folder_name):
    """Load only memory benchmark files ending in 'memory.csv'."""
    folder = RESULTS_DIR / folder_name

    files = sorted(folder.rglob("*memory.csv")) if folder.exists() else []

    frames = []

    for path in files:
        try:
            df = pd.read_csv(path, on_bad_lines="skip")
        except Exception as exc:
            print(f"[WARNING] Could not read memory file {path}: {exc}")
            continue

        required = [
            "algorithm",
            "instance_id",
            "n",
            "capacity",
            "additional_peak_memory_mb",
            "additional_private_mb",
        ]

        missing = [col for col in required if col not in df.columns]

        if missing:
            print(
                f"[WARNING] Memory file {path} is missing columns {missing}; "
                "skipping it."
            )
            continue

        if df.empty:
            continue

        df["_source_file"] = str(path.relative_to(ROOT))
        frames.append(df)

    if not frames:
        return pd.DataFrame()

    data = pd.concat(frames, ignore_index=True, sort=False)

    data["algorithm"] = data["algorithm"].map(canonical_algorithm)

    numeric_columns = [
        "n",
        "capacity",
        "additional_peak_memory_mb",
        "additional_private_mb",
    ]

    for col in numeric_columns:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    # Keep only valid, non-negative measurements.
    for metric in MEMORY_METRICS:
        data.loc[data[metric] < 0, metric] = pd.NA

    data = data.dropna(
        subset=[
            "algorithm",
            "instance_id",
            "n",
            "additional_peak_memory_mb",
            "additional_private_mb",
        ]
    )

    # If multiple memory exports contain the same algorithm/instance,
    # keep the last copy encountered.
    data = data.drop_duplicates(
        subset=["algorithm", "instance_id"],
        keep="last",
    )

    return data


# --------------------------------------------------
# Memory graphs
# --------------------------------------------------

def plot_memory_vs_n(data, folder_name, metric, ylabel):
    """Plot measured additional memory against the number of items."""
    valid = data.dropna(subset=["n", metric]).copy()

    if valid.empty:
        print(f"[SKIP] No valid {metric} data for {folder_name}.")
        return

    # Median is less sensitive to unusually large/small instances.
    summary = (
        valid
        .groupby(["n", "algorithm"], as_index=False)[metric]
        .median()
    )

    plt.figure(figsize=(10, 6))

    for alg in GROUPS[folder_name]:
        part = summary[summary["algorithm"] == alg]

        if not part.empty:
            plt.plot(
                part["n"],
                part[metric],
                marker="o",
                linewidth=2,
                label=alg,
            )

    plt.xlabel("Number of items (n)")
    plt.ylabel(ylabel)
    plt.title(
        folder_name.replace("_", " ").title()
        + ": Additional Memory vs Problem Size"
    )
    plt.grid(True, alpha=0.3)
    plt.legend()

    filename = f"{folder_name}_{metric}_vs_n.png"
    save_plot(filename, MEMORY_OUTPUT_DIR)


def plot_dp_memory_vs_capacity(data, metric, ylabel):
    """Plot DP memory measurements against knapsack capacity."""
    valid = data.dropna(subset=["capacity", metric]).copy()

    if valid.empty:
        print(f"[SKIP] No valid DP {metric} data for capacity graph.")
        return

    plt.figure(figsize=(10, 6))

    for alg in GROUPS["dynamic_programming"]:
        part = valid[valid["algorithm"] == alg]

        if not part.empty:
            plt.scatter(
                part["capacity"],
                part[metric],
                s=15,
                alpha=0.4,
                label=alg,
            )

    plt.xlabel("Knapsack capacity (W)")
    plt.ylabel(ylabel)
    plt.title("Dynamic Programming: Additional Memory vs Capacity")
    plt.grid(True, alpha=0.3)
    plt.legend()

    filename = f"dp_{metric}_vs_capacity.png"
    save_plot(filename, MEMORY_OUTPUT_DIR)


def plot_memory(data, folder_name):
    """Generate memory graphs for one algorithm family."""
    if data.empty:
        print(f"[SKIP] No memory data for {folder_name}.")
        return

    MEMORY_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # One memory-versus-n graph for each metric.
    for metric, ylabel in MEMORY_METRICS.items():
        plot_memory_vs_n(data, folder_name, metric, ylabel)

    # Capacity has a particularly direct effect on DP table size.
    if folder_name == "dynamic_programming":
        for metric, ylabel in MEMORY_METRICS.items():
            plot_dp_memory_vs_capacity(data, metric, ylabel)



def plot_bottom_up_time_vs_capacity(data):

    if data.empty:
        print("[SKIP] No Dynamic Programming data.")
        return

    # Keep only Bottom-Up DP results.
    bottom_up = data[
    (data["algorithm"] == "Bottom Up") &
    (data["status"] != "TIMEOUT") &
    (data["capacity"] != 252450)
    ].copy()

    bottom_up = bottom_up.dropna(
        subset=["capacity", "average_time_us"]
    )

    if bottom_up.empty:
        print("[SKIP] No Bottom Up results.")
        return

    # Create capacity intervals of 5000.
    interval_size = 20000
    bottom_up["capacity_interval"] = (
        bottom_up["capacity"] // interval_size
    ) * interval_size

    # Calculate average execution time per interval.
    summary = (
        bottom_up.groupby("capacity_interval")
        .agg(
            average_time=("average_time_us", "mean"),
            min_capacity=("capacity", "min"),
            max_capacity=("capacity", "max"),
            instance_count=("capacity", "count")
        )
        .reset_index()
        .sort_values("capacity_interval")
    )

    # Create readable interval labels.
    summary["interval_label"] = summary.apply(
        lambda row:
        f'{int(row["min_capacity"]):,}–{int(row["max_capacity"]):,}',
        axis=1
    )

    plt.figure(figsize=(11, 6))

    plt.bar(
        summary["interval_label"],
        summary["average_time"],
        width=0.65
    )

    plt.xlabel("Knapsack Capacity Intervals (W)")
    plt.ylabel("Average Execution Time (µs)")
    plt.title("Bottom-Up DP: Average Execution Time by Capacity Interval")

    plt.xticks(rotation=35, ha="right")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    path = OUTPUT_DIR / "12_bottom_up_time_vs_capacity.png"

    plt.savefig(path, dpi=220, bbox_inches="tight")
    plt.close()

    print(f"[SAVED] {path.relative_to(ROOT)}")

    # Save the numerical summary too.
    summary.to_csv(
        OUTPUT_DIR / "12_bottom_up_time_vs_capacity.csv",
        index=False
    )


def plot_exhaustive_memory_comparison(data):

    if data.empty:
        print("[SKIP] No exhaustive memory data.")
        return

    required = [
        "algorithm",
        "n",
        "additional_peak_memory_mb"
    ]

    if not all(col in data.columns for col in required):
        print("[SKIP] Missing memory columns.")
        return

    valid = data.copy()

    # Keep completed executions for a fair comparison.
    if "status" in valid.columns:
        valid = valid[
            valid["status"].astype(str).str.upper().isin(
                ["COMPLETED", "SUCCESS", "OK"]
            )
        ]

    valid = valid.dropna(
        subset=["n", "additional_peak_memory_mb"]
    )

    algorithms = [
        "Recursive DFS",
        "Iterative DFS",
        "BFS"
    ]

    summary = (
        valid[valid["algorithm"].isin(algorithms)]
        .groupby(["n", "algorithm"])
        ["additional_peak_memory_mb"]
        .median()
        .reset_index()
        .sort_values("n")
    )

    if summary.empty:
        print("[SKIP] No completed exhaustive memory results.")
        return

    plt.figure(figsize=(10, 6))

    for algorithm in algorithms:

        part = summary[summary["algorithm"] == algorithm]

        if not part.empty:
            plt.plot(
                part["n"],
                part["additional_peak_memory_mb"],
                marker="o",
                linewidth=2,
                label=algorithm
            )

    plt.xlabel("Number of Items (n)")
    plt.ylabel("Additional Peak Memory (MB)")
    plt.title("Exhaustive Search: Memory Consumption vs Problem Size")

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    path = OUTPUT_DIR / "15_exhaustive_memory_comparison.png"

    plt.savefig(path, dpi=220, bbox_inches="tight")
    plt.close()

    print(f"[SAVED] {path.relative_to(ROOT)}")


def plot_recursive_vs_iterative_time(data):

    if data.empty:
        print("[SKIP] No exhaustive timing data.")
        return

    algorithms = [
        "Recursive DFS",
        "Iterative DFS"
    ]

    valid = data[
        data["algorithm"].isin(algorithms)
    ].copy()

    # Only compare completed executions.
    if "status" in valid.columns:
        valid = valid[
            valid["status"].astype(str).str.upper().isin(
                ["COMPLETED", "SUCCESS", "OK"]
            )
        ]

    valid = valid.dropna(
        subset=["n", "average_time_us"]
    )

    if valid.empty:
        print("[SKIP] No completed DFS results.")
        return

    summary = (
        valid.groupby(["n", "algorithm"])
        ["average_time_us"]
        .median()
        .reset_index()
        .sort_values("n")
    )

    plt.figure(figsize=(10, 6))

    for algorithm in algorithms:

        part = summary[summary["algorithm"] == algorithm]

        if not part.empty:
            plt.plot(
                part["n"],
                part["average_time_us"] / 1000,
                marker="o",
                linewidth=2,
                label=algorithm
            )

    plt.xlabel("Number of Items (n)")
    plt.ylabel("Execution Time (ms)")
    plt.title("Recursive DFS vs Iterative DFS: Execution Time")

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    path = OUTPUT_DIR / "16_recursive_vs_iterative_time.png"

    plt.savefig(path, dpi=220, bbox_inches="tight")
    plt.close()

    print(f"[SAVED] {path.relative_to(ROOT)}")

def plot_exhaustive_theoretical_space_complexity():

    n_values = list(range(1, 31))

    recursive_dfs = n_values
    iterative_dfs = n_values
    bfs = [2 ** n for n in n_values]

    plt.figure(figsize=(10, 6))

    plt.plot(
        n_values, recursive_dfs,
        marker="o",
        label="Recursive DFS - O(n)"
    )

    plt.plot(
        n_values, iterative_dfs,
        linestyle="--",
        linewidth=2,
        label="Iterative DFS - O(n)"
    )

    plt.plot(
        n_values, bfs,
        marker="s",
        label="BFS - O(2^n)"
    )

    plt.yscale("log")
    plt.xlabel("Number of Items (n)")
    plt.ylabel("Theoretical Space Complexity (log scale)")
    plt.title("Exhaustive Search: Theoretical Space Complexity")

    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    plt.tight_layout()

    path = OUTPUT_DIR / "17_exhaustive_theoretical_space_complexity.png"

    plt.savefig(path, dpi=220, bbox_inches="tight")
    plt.close()

    print(f"[SAVED] {path.relative_to(ROOT)}")


def analyze_dp_correctness(dp, exhaustive):
    """
    Compare Top-Down and Bottom-Up, then compare each DP algorithm
    against each exhaustive algorithm on shared completed instances.
    """

    dp_algorithms = ["Top Down", "Bottom Up"]
    exhaustive_algorithms = ["Recursive DFS", "Iterative DFS", "BFS"]

    data = pd.concat([dp, exhaustive], ignore_index=True)

    required = {"algorithm", "instance_id", "status", "total_value"}
    if not required.issubset(data.columns):
        print("[SKIP] Missing columns for correctness analysis.")
        return

    data = data[data["algorithm"].isin(
        dp_algorithms + exhaustive_algorithms
    )].copy()

    data["total_value"] = pd.to_numeric(
        data["total_value"], errors="coerce"
    )

    data = data.drop_duplicates(
        subset=["algorithm", "instance_id"], keep="last"
    )

    values = data.pivot(
        index="instance_id",
        columns="algorithm",
        values="total_value"
    )

    statuses = data.pivot(
        index="instance_id",
        columns="algorithm",
        values="status"
    )

    summaries = []

    def compare(a, b):
        if a not in values.columns or b not in values.columns:
            return

        common = (
            statuses[a].eq("COMPLETED")
            & statuses[b].eq("COMPLETED")
            & values[a].notna()
            & values[b].notna()
        )

        count = int(common.sum())
        matches = int(
            (values.loc[common, a] == values.loc[common, b]).sum()
        )
        mismatches = count - matches

        summaries.append({
            "comparison": f"{a} vs {b}",
            "comparable_instances": count,
            "matching_instances": matches,
            "mismatching_instances": mismatches,
            "agreement_percent": (
                100 * matches / count if count else float("nan")
            )
        })

    # 1. Top-Down vs Bottom-Up
    compare("Top Down", "Bottom Up")

    # 2. Each DP implementation vs each exhaustive implementation
    for dp_alg in dp_algorithms:
        for ex_alg in exhaustive_algorithms:
            compare(dp_alg, ex_alg)

    summary = pd.DataFrame(summaries)

    output = OUTPUT_DIR / "12_solution_correctness_summary.csv"
    summary.to_csv(output, index=False)

    print("\n=== SOLUTION CORRECTNESS ===")
    print(summary.to_string(index=False))
    print(f"\n[SAVED] {output.relative_to(ROOT)}")


def generate_table7_values(exhaustive, dp):
    """
    Generate Table 7 from completed 0/1 benchmark executions.
    Times are converted from microseconds to milliseconds.
    """

    algorithms = [
        "Recursive DFS",
        "Iterative DFS",
        "BFS",
        "Top Down",
        "Bottom Up",
    ]

    # Keep the sizes required by the report, even if some were not tested.
    sizes = [10, 20, 30, 50, 75, 100, 150, 250, 400, 650]

    print("\n" + "=" * 75)
    print("TABLE 7 - MEAN EXECUTION TIME (ms)")
    print("=" * 75)

    # Reuse the already-loaded data.
    data = pd.concat([exhaustive, dp], ignore_index=True)

    if data.empty:
        print("[ERROR] No 0/1 benchmark data found.")
        return

    data = data[
        data["algorithm"].isin(algorithms)
        & (data["status"] == "COMPLETED")
    ].copy()

    data["n"] = pd.to_numeric(data["n"], errors="coerce")
    data["average_time_us"] = pd.to_numeric(
        data["average_time_us"], errors="coerce"
    )

    data = data.dropna(subset=["n", "average_time_us"])

    # Calculate mean execution time in milliseconds.
    summary = (
        data.groupby(["n", "algorithm"])["average_time_us"]
        .mean()
        .div(1000)
        .unstack("algorithm")
        .reindex(index=sizes, columns=algorithms)
    )

    # Save the actual table as CSV.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / "table7_mean_execution_times.csv"

    summary.to_csv(
        output_path,
        index_label="n",
        float_format="%.3f",
        na_rep="",
    )

    print(f"\n[SAVED] {output_path.relative_to(ROOT)}")

    print("\nMean execution times (ms):")
    print(summary.to_string(na_rep="—", float_format=lambda x: f"{x:.3f}"))

    # Print LaTeX-ready rows for convenience.
    print("\nLATEX-READY ROWS:")
    print("n & Rec. DFS & Iter. DFS & BFS & Top-Down & Bottom-Up \\\\")

    for n, row in summary.iterrows():
        values = [
            f"{value:.3f}" if pd.notna(value) else "--"
            for value in row
        ]

        print(f"{int(n)} & " + " & ".join(values) + r" \\")

    # Save completed-instance counts separately.
    counts = (
        data.groupby(["n", "algorithm"])
        .size()
        .unstack("algorithm")
        .reindex(index=sizes, columns=algorithms)
        .fillna(0)
        .astype(int)
    )

    counts_path = OUTPUT_DIR / "table7_completed_instance_counts.csv"
    counts.to_csv(counts_path, index_label="n")

    print(f"\n[SAVED] {counts_path.relative_to(ROOT)}")
    print("\nCompleted instances per algorithm and size:")
    print(counts.to_string())

    print("\n[INFO] Only COMPLETED executions are included.")
    print("[INFO] Missing values mean no completed result was available.")



def generate_greedy_quality_gap_csv(data):
    """
    Generate fractional greedy solution-quality gap CSVs.

    Greedy Ratio is used as the optimal reference.
    Generates:
      1. Per-instance quality gaps.
      2. Mean and maximum quality gaps grouped by n.
    """

    algorithms = ["Highest Value", "Lowest Weight", "Greedy Ratio"]

    d = available(data, algorithms).copy()

    if d.empty or "total_value" not in d.columns:
        print("[SKIP] No fractional solution values available.")
        return

    # Keep only completed executions.
    d = d[d["status"] == "COMPLETED"].copy()

    d["total_value"] = pd.to_numeric(
        d["total_value"], errors="coerce"
    )
    d["n"] = pd.to_numeric(d["n"], errors="coerce")

    d = d.dropna(
        subset=["instance_id", "n", "total_value"]
    )

    # Avoid duplicate results for the same algorithm and instance.
    d = d.drop_duplicates(
        subset=["algorithm", "instance_id"],
        keep="last"
    )

    # Put the three algorithm results on the same row per instance.
    values = d.pivot(
        index=["instance_id", "n"],
        columns="algorithm",
        values="total_value"
    )

    if not all(alg in values.columns for alg in algorithms):
        print("[SKIP] Not all three greedy algorithms are available.")
        return

    # Only compare instances completed by all three algorithms.
    values = values.dropna(subset=algorithms).reset_index()

    if values.empty:
        print("[SKIP] No instances completed by all three algorithms.")
        return

    # Calculate percentage gaps relative to Greedy Ratio.
    denominator = values["Greedy Ratio"].replace(0, float("nan"))

    values["Highest Value gap (%)"] = (
        100 * (values["Greedy Ratio"] - values["Highest Value"])
        / denominator
    )

    values["Lowest Weight gap (%)"] = (
        100 * (values["Greedy Ratio"] - values["Lowest Weight"])
        / denominator
    )

    values["Greedy Ratio gap (%)"] = 0.0

    # --------------------------------------------------
    # 1. Per-instance CSV
    # --------------------------------------------------

    instance_path = OUTPUT_DIR / "greedy_quality_gap_by_instance.csv"

    values.to_csv(
        instance_path,
        index=False,
        float_format="%.6f"
    )

    print(f"[SAVED] {instance_path.relative_to(ROOT)}")

    # --------------------------------------------------
    # 2. Mean and maximum gap grouped by n
    # --------------------------------------------------

    summary = (
        values.groupby("n")
        .agg(
            **{
                "Highest value (mean)": (
                    "Highest Value gap (%)", "mean"
                ),
                "Highest value (max)": (
                    "Highest Value gap (%)", "max"
                ),
                "Lowest weight (mean)": (
                    "Lowest Weight gap (%)", "mean"
                ),
                "Lowest weight (max)": (
                    "Lowest Weight gap (%)", "max"
                ),
            }
        )
        .reset_index()
        .sort_values("n")
    )

    summary_path = OUTPUT_DIR / "greedy_quality_gap_summary.csv"

    summary.to_csv(
        summary_path,
        index=False,
        float_format="%.3f"
    )

    print(f"[SAVED] {summary_path.relative_to(ROOT)}")

    print("\n=== GREEDY SOLUTION-QUALITY GAP (%) ===")
    print(summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}"
    ))

    print(f"\nInstances compared: {len(values)}")
    print("[INFO] Only instances completed by all three algorithms are included.")


def generate_table10_greedy_execution_csv(data):
    """
    Generate Table 10: Mean execution time (ms) of fractional
    greedy strategies, grouped by number of items.
    """

    algorithms = [
        "Highest Value",
        "Lowest Weight",
        "Greedy Ratio"
    ]

    sizes = [
        10, 20, 30, 50, 75,
        100, 150, 250, 400, 650,
        1000, 1600, 2500, 4000, 10000
    ]

    print("\n" + "=" * 75)
    print("TABLE 10 - GREEDY STRATEGIES EXECUTION TIME (ms)")
    print("=" * 75)

    d = available(data, algorithms).copy()

    if d.empty:
        print("[ERROR] No fractional benchmark data found.")
        return

    # Keep completed executions only.
    d = d[d["status"] == "COMPLETED"].copy()

    d["n"] = pd.to_numeric(d["n"], errors="coerce")
    d["average_time_us"] = pd.to_numeric(
        d["average_time_us"], errors="coerce"
    )

    d = d.dropna(
        subset=["instance_id", "n", "average_time_us"]
    )

    # Avoid duplicate results for the same algorithm and instance.
    d = d.drop_duplicates(
        subset=["algorithm", "instance_id"],
        keep="last"
    )

    # Calculate mean execution time in milliseconds.
    summary = (
        d.groupby(["n", "algorithm"])["average_time_us"]
        .mean()
        .div(1000)
        .unstack("algorithm")
        .reindex(index=sizes, columns=algorithms)
    )

    # Save CSV.
    output_path = OUTPUT_DIR / "table10_greedy_execution_times.csv"

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary.to_csv(
        output_path,
        index_label="n",
        float_format="%.3f",
        na_rep=""
    )

    print(f"\n[SAVED] {output_path.relative_to(ROOT)}")

    # Display results.
    print("\nMean execution time (ms):")
    print(summary.to_string(
        na_rep="—",
        float_format=lambda x: f"{x:.3f}"
    ))

    # Print LaTeX-ready rows.
    print("\nLATEX-READY ROWS:")
    print("n & Highest Value & Lowest Weight & Ratio \\\\")

    for n, row in summary.iterrows():
        values = [
            f"{value:.3f}" if pd.notna(value) else "--"
            for value in row
        ]

        print(f"{int(n)} & " + " & ".join(values) + r" \\")

    # Save the number of completed instances used per mean.
    counts = (
        d.groupby(["n", "algorithm"])
        .size()
        .unstack("algorithm")
        .reindex(index=sizes, columns=algorithms)
        .fillna(0)
        .astype(int)
    )

    counts_path = OUTPUT_DIR / "table10_greedy_execution_counts.csv"
    counts.to_csv(counts_path, index_label="n")

    print(f"\n[SAVED] {counts_path.relative_to(ROOT)}")
    print("\nCompleted instances per strategy:")
    print(counts.to_string())

    print("\n[INFO] TIMEOUT and failed executions are excluded.")


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    print("Loading normal benchmark CSV files...")

    exhaustive = load_group("exhaustive")
    dp = load_group("dynamic_programming")
    fractional = load_group("fractional")

    print(f"Exhaustive rows: {len(exhaustive)}")
    print(f"Dynamic Programming rows: {len(dp)}")
    print(f"Fractional rows: {len(fractional)}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Original timing, timeout, and solution-quality graphs.
    plot_exhaustive(exhaustive)

    # New Exhaustive Search analyses:
    # 1. Compare objective values returned by all three algorithms.
    # 2. Calculate completion rates and largest solvable sizes.
    analyze_exhaustive_solutions(exhaustive)
    analyze_exhaustive_completion(exhaustive)

    # Recursive vs Iterative DFS execution time
    plot_recursive_vs_iterative_time(exhaustive)

    # Exhaustive Search memory comparison
    exhaustive_memory = load_memory_group("exhaustive")
    plot_exhaustive_memory_comparison(exhaustive_memory)

    plot_dp(dp)
    plot_exhaustive_vs_dp(exhaustive, dp)
    plot_fractional(fractional)
    plot_bottom_up_time_vs_capacity(dp)
    plot_exhaustive_theoretical_space_complexity()
    analyze_dp_correctness(dp, exhaustive)
    generate_table7_values(exhaustive, dp)
    generate_greedy_quality_gap_csv(fractional)
    generate_table10_greedy_execution_csv(fractional)


    # Additional memory graphs from the separate *memory.csv files.
    print("\nLoading memory benchmark CSV files...")

    for folder_name in GROUPS:
        memory_data = load_memory_group(folder_name)

        print(f"{folder_name} memory rows: {len(memory_data)}")

        plot_memory(memory_data, folder_name)

    print("\nFinished.")
    print(f"All graphs are saved in: {OUTPUT_DIR}")
    print(f"Memory graphs are saved in: {MEMORY_OUTPUT_DIR}")


if __name__ == "__main__":
    main()
