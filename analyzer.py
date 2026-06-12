"""Indonesia Data Analyst job market analysis.

Loads 120 job postings from ``data/jobs.csv`` and produces three
visualizations (top skills, salary distribution by level, jobs per
location) plus a console report: most demanded skill, highest paying
location, average salary per level, and the remote vs onsite split.

Run with: ``python analyzer.py``
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections import Counter
from typing import Optional

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
DATA_PATH: str = os.path.join(BASE_DIR, "data", "jobs.csv")
GENERATOR_PATH: str = os.path.join(BASE_DIR, "data", "generator.py")
LEVEL_ORDER: list = ["Entry", "Mid", "Senior"]


def load_jobs() -> Optional[pd.DataFrame]:
    """Load the job postings dataset, generating it first if missing.

    Returns:
        Jobs DataFrame with an added ``salary_avg`` column, or ``None``
        on failure.
    """
    try:
        if not os.path.exists(DATA_PATH):
            print("[INFO] Dataset missing — running data/generator.py ...")
            subprocess.run([sys.executable, GENERATOR_PATH], check=True)
        df = pd.read_csv(DATA_PATH)
        df["salary_avg"] = (df["salary_min"] + df["salary_max"]) / 2
        return df
    except (OSError, subprocess.CalledProcessError, pd.errors.ParserError, KeyError) as exc:
        print(f"[ERROR] Could not load jobs data: {exc}")
        return None


def count_skills(df: pd.DataFrame) -> Counter:
    """Count skill demand across all postings.

    Args:
        df: Jobs data with a ``required_skills`` column.

    Returns:
        Counter mapping skill -> number of postings requiring it.
    """
    try:
        counter: Counter = Counter()
        for skills in df["required_skills"].dropna():
            counter.update(s.strip() for s in str(skills).split(","))
        return counter
    except (KeyError, AttributeError) as exc:
        print(f"[ERROR] Skill counting failed: {exc}")
        return Counter()


def save_top_skills(df: pd.DataFrame) -> None:
    """Save a bar chart of the top 10 most demanded skills.

    Args:
        df: Jobs data.
    """
    try:
        top10 = count_skills(df).most_common(10)
        if not top10:
            print("[WARN] No skills found; skipping top_skills.png")
            return
        skills, counts = zip(*top10)
        plt.figure(figsize=(11, 6))
        bars = plt.bar(skills, counts, color="#2980b9", edgecolor="black", alpha=0.85)
        plt.bar_label(bars, padding=2)
        plt.title("Top 10 Skill Paling Dicari — Data Analyst Indonesia")
        plt.xlabel("Skill")
        plt.ylabel("Jumlah Lowongan")
        plt.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        out_path = os.path.join(BASE_DIR, "top_skills.png")
        plt.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close()
        print(f"[OK] Saved {out_path}")
    except (OSError, ValueError) as exc:
        print(f"[ERROR] Top skills chart failed: {exc}")


def save_salary_distribution(df: pd.DataFrame) -> None:
    """Save a box plot of average salary by experience level.

    Args:
        df: Jobs data with ``salary_avg``.
    """
    try:
        data = [
            df.loc[df["experience_level"] == lvl, "salary_avg"] / 1_000_000
            for lvl in LEVEL_ORDER
        ]
        plt.figure(figsize=(10, 6))
        box = plt.boxplot(data, tick_labels=LEVEL_ORDER, patch_artist=True)
        for patch, color in zip(box["boxes"], ["#aed6f1", "#5dade2", "#2471a3"]):
            patch.set_facecolor(color)
        plt.title("Distribusi Gaji Data Analyst per Level Pengalaman")
        plt.xlabel("Level Pengalaman")
        plt.ylabel("Gaji Rata-rata (juta Rp/bulan)")
        plt.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        out_path = os.path.join(BASE_DIR, "salary_distribution.png")
        plt.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close()
        print(f"[OK] Saved {out_path}")
    except (KeyError, OSError, ValueError) as exc:
        print(f"[ERROR] Salary distribution chart failed: {exc}")


def save_location_jobs(df: pd.DataFrame) -> None:
    """Save a horizontal bar chart of job counts per location.

    Args:
        df: Jobs data.
    """
    try:
        counts = df["location"].value_counts().sort_values()
        plt.figure(figsize=(10, 6))
        bars = plt.barh(counts.index, counts.values, color="#27ae60", edgecolor="black", alpha=0.85)
        plt.bar_label(bars, padding=3)
        plt.title("Jumlah Lowongan Data Analyst per Lokasi")
        plt.xlabel("Jumlah Lowongan")
        plt.ylabel("Lokasi")
        plt.grid(axis="x", alpha=0.3)
        plt.tight_layout()
        out_path = os.path.join(BASE_DIR, "location_jobs.png")
        plt.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close()
        print(f"[OK] Saved {out_path}")
    except (KeyError, OSError, ValueError) as exc:
        print(f"[ERROR] Location chart failed: {exc}")


def print_report(df: pd.DataFrame) -> None:
    """Print the job market summary report to stdout.

    Args:
        df: Jobs data with ``salary_avg``.
    """
    try:
        print("\n" + "=" * 62)
        print("LAPORAN PASAR KERJA DATA ANALYST INDONESIA")
        print("=" * 62)

        skill_counts = count_skills(df)
        if skill_counts:
            top_skill, top_count = skill_counts.most_common(1)[0]
            print(
                f"Skill paling dicari      : {top_skill} "
                f"({top_count}/{len(df)} lowongan, {top_count / len(df) * 100:.0f}%)"
            )

        loc_salary = df.groupby("location")["salary_avg"].mean()
        print(
            f"Lokasi gaji tertinggi    : {loc_salary.idxmax()} "
            f"(rata-rata Rp {loc_salary.max() / 1e6:.1f} jt/bulan)"
        )

        print("Gaji rata-rata per level :")
        for lvl in LEVEL_ORDER:
            avg = df.loc[df["experience_level"] == lvl, "salary_avg"].mean()
            print(f"  {lvl:<7}: Rp {avg / 1e6:.1f} jt/bulan")

        remote = int((df["location"] == "Remote").sum())
        onsite = len(df) - remote
        print(
            f"Remote vs onsite         : {remote} remote / {onsite} onsite "
            f"({remote / len(df) * 100:.0f}% remote)"
        )
        print("=" * 62)
    except (KeyError, ValueError, ZeroDivisionError) as exc:
        print(f"[ERROR] Report failed: {exc}")


def main() -> None:
    """Run the full job market analysis."""
    try:
        df = load_jobs()
        if df is None or df.empty:
            raise SystemExit(1)
        save_top_skills(df)
        save_salary_distribution(df)
        save_location_jobs(df)
        print_report(df)
    except SystemExit:
        raise
    except Exception as exc:
        print(f"[ERROR] Analysis failed: {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
