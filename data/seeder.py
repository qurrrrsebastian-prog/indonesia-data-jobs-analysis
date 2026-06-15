"""
Dummy data seeder for Indonesia Data Jobs Analysis. Author: Avatar Putra Sigit.

Generates ~120 realistic data-analyst job postings and stores them in the
SQLite ``dummy_data`` table via ``core.database.seed_dummy_data``. The generic
``dummy_data`` schema is (category, value, label); we encode each posting as:

    category = "data_jobs"
    value    = average monthly salary (Rupiah)
    label    = "job_title|location|experience_level|skill,skill,..."

Idempotent: ``seed_jobs`` is a no-op when the category already has rows.
"""
from __future__ import annotations

import os
import random
import sys
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.database import init_db, seed_dummy_data, get_dummy_data  # noqa: E402

CATEGORY: str = "data_jobs"

JOB_TITLES: List[str] = [
    "Junior Data Analyst",
    "Data Analyst",
    "Data Analyst - Finance",
    "Data Analyst - Marketing",
    "Business Intelligence Analyst",
    "Product Data Analyst",
    "Operations Data Analyst",
    "Senior Data Analyst",
]
LOCATIONS: List[str] = ["Jakarta", "Surabaya", "Bandung", "Yogyakarta", "Remote"]
LEVELS: List[str] = ["Entry", "Mid", "Senior"]
SKILLS: List[str] = [
    "SQL", "Python", "Excel", "Tableau", "PowerBI",
    "Statistics", "R", "Looker", "BigQuery", "Spark",
]
# Approximate monthly salary band (Rupiah) per experience level.
SALARY_BANDS: Dict[str, tuple] = {
    "Entry": (5_000_000, 9_000_000),
    "Mid": (8_000_000, 15_000_000),
    "Senior": (14_000_000, 28_000_000),
}


def _build_rows(n: int = 120, seed: int = 42) -> List[Dict[str, object]]:
    """Build ``n`` synthetic job-posting rows for the dummy_data table.

    Args:
        n: Number of rows to generate.
        seed: RNG seed for reproducibility.

    Returns:
        A list of {"value": float, "label": str} dicts.
    """
    try:
        rng = random.Random(seed)
        rows: List[Dict[str, object]] = []
        for _ in range(n):
            level = rng.choice(LEVELS)
            title = rng.choice(JOB_TITLES)
            location = rng.choice(LOCATIONS)
            low, high = SALARY_BANDS[level]
            salary_avg = float(rng.randint(low, high))
            skills = ", ".join(rng.sample(SKILLS, k=rng.randint(2, 5)))
            label = f"{title}|{location}|{level}|{skills}"
            rows.append({"value": salary_avg, "label": label})
        return rows
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[ERROR] Seed row generation failed: {exc}")
        return []


def seed_jobs(force: bool = False) -> int:
    """Seed dummy job rows into SQLite if the category is empty.

    Args:
        force: When True, seed even if rows already exist.

    Returns:
        Number of rows inserted (0 if skipped or on failure).
    """
    try:
        init_db()
        if not force and get_dummy_data(CATEGORY, limit=1):
            return 0
        rows = _build_rows()
        if not rows:
            return 0
        seed_dummy_data(CATEGORY, rows)
        return len(rows)
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[ERROR] seed_jobs failed: {exc}")
        return 0


if __name__ == "__main__":
    inserted = seed_jobs(force="--force" in sys.argv)
    print(f"[OK] Seeded {inserted} dummy job rows into category '{CATEGORY}'.")
