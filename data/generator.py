"""Generate a synthetic Indonesian Data Analyst job postings dataset.

Produces 120 job postings with realistic structure: Jakarta holds ~50%
of postings, salaries scale with experience level, and required skills
are sampled with market-like weights (SQL/Excel/Python dominate).
Saved to ``data/jobs.csv``.
"""

from __future__ import annotations

import os
import random
from datetime import date, timedelta
from typing import Dict, List, Tuple

import pandas as pd

SEED: int = 42
N_JOBS: int = 120

LOCATIONS: List[str] = ["Jakarta", "Surabaya", "Bandung", "Yogyakarta", "Remote"]
LOCATION_WEIGHTS: List[float] = [50, 15, 13, 9, 13]  # Jakarta ~50%.

EXPERIENCE_LEVELS: List[str] = ["Entry", "Mid", "Senior"]
LEVEL_WEIGHTS: List[float] = [40, 40, 20]

# Monthly salary bands in IDR per experience level.
SALARY_BANDS: Dict[str, Tuple[int, int]] = {
    "Entry": (5_000_000, 8_000_000),
    "Mid": (8_000_000, 15_000_000),
    "Senior": (15_000_000, 25_000_000),
}

SKILLS: List[str] = [
    "Python", "SQL", "Excel", "Tableau", "PowerBI",
    "ML", "Statistics", "R", "Spark", "Hadoop",
]
SKILL_WEIGHTS: List[float] = [20, 24, 18, 10, 12, 6, 7, 4, 2, 2]

JOB_TITLES: List[str] = [
    "Data Analyst", "Junior Data Analyst", "Senior Data Analyst",
    "Business Intelligence Analyst", "Data Analyst - Marketing",
    "Data Analyst - Finance", "Product Data Analyst", "Operations Data Analyst",
]

COMPANIES: List[str] = [
    "Tokopedia", "Gojek", "Traveloka", "Bukalapak", "Blibli", "Telkom Indonesia",
    "Bank Mandiri", "BCA Digital", "Shopee Indonesia", "OVO", "Dana", "Ajaib",
    "Ruangguru", "Halodoc", "Kredivo", "XL Axiata", "Astra International",
    "Unilever Indonesia", "Pertamina Digital", "eFishery",
]


def pick_skills() -> str:
    """Sample 3-6 distinct required skills using market-like weights.

    Returns:
        Comma-separated skill string.
    """
    try:
        n_skills = random.randint(3, 6)
        chosen: List[str] = []
        pool = SKILLS.copy()
        weights = SKILL_WEIGHTS.copy()
        for _ in range(n_skills):
            skill = random.choices(pool, weights=weights)[0]
            idx = pool.index(skill)
            pool.pop(idx)
            weights.pop(idx)
            chosen.append(skill)
        return ", ".join(chosen)
    except (ValueError, IndexError) as exc:
        print(f"[WARN] Skill sampling failed, using defaults: {exc}")
        return "SQL, Excel, Python"


def generate_job(job_id: int) -> Dict[str, object]:
    """Generate one job posting row.

    Args:
        job_id: Sequential identifier.

    Returns:
        Dict with all job posting columns; empty dict on failure.
    """
    try:
        level = random.choices(EXPERIENCE_LEVELS, weights=LEVEL_WEIGHTS)[0]
        band_min, band_max = SALARY_BANDS[level]
        salary_min = random.randint(band_min, band_min + (band_max - band_min) // 2)
        salary_max = random.randint(salary_min + 1_000_000, band_max + 1_000_000)
        posted = date(2026, 1, 1) + timedelta(days=random.randint(0, 150))
        return {
            "id": job_id,
            "job_title": random.choice(JOB_TITLES),
            "company": random.choice(COMPANIES),
            "location": random.choices(LOCATIONS, weights=LOCATION_WEIGHTS)[0],
            "salary_min": salary_min,
            "salary_max": salary_max,
            "required_skills": pick_skills(),
            "experience_level": level,
            "posted_date": posted.isoformat(),
        }
    except (KeyError, ValueError) as exc:
        print(f"[WARN] Failed to generate job {job_id}: {exc}")
        return {}


def main() -> None:
    """Generate the job postings dataset and save it next to this script."""
    try:
        random.seed(SEED)
        rows = [generate_job(i + 1) for i in range(N_JOBS)]
        rows = [r for r in rows if r]
        if not rows:
            raise RuntimeError("No valid job postings were generated.")
        df = pd.DataFrame(rows)

        out_dir = os.path.dirname(os.path.abspath(__file__))
        out_path = os.path.join(out_dir, "jobs.csv")
        df.to_csv(out_path, index=False)
        print(f"[OK] Generated {len(df)} job postings -> {out_path}")
        print(df["location"].value_counts().to_string())
    except (OSError, RuntimeError) as exc:
        print(f"[ERROR] {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
