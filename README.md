# 💼 Indonesia Data Jobs Analysis

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.1-150458?logo=pandas&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-3.8-11557C)

Labor market analysis of **120 Data Analyst job postings** across Indonesia (Jakarta, Surabaya, Bandung, Yogyakarta, Remote). Quantifies which skills employers actually demand, how salaries scale with experience, and where the jobs are — the research every aspiring data analyst should do before choosing what to learn next.

## ✨ Features

- 🏆 **Skill demand ranking** — top 10 most-required skills across all postings, with counts
- 💰 **Salary box plots** — full distribution (median, quartiles, outliers) per experience level
- 🗺️ **Geographic breakdown** — horizontal bar chart of postings per location
- 📋 **Console market report** — most demanded skill, highest-paying location, average salary per level, remote vs onsite ratio
- 🔄 **Self-healing data** — dataset auto-generates on first run if missing

## 🛠️ Tech Stack

Python · Pandas · Matplotlib

## 🚀 How to Run

```bash
cd indonesia-data-jobs-analysis
pip install -r requirements.txt
python data/generator.py
python analyzer.py
```

Outputs: `top_skills.png`, `salary_distribution.png`, `location_jobs.png`, plus a console report.

## 🔑 Key Insights

1. **Python is the single most demanded skill, required in 74% of postings (89/120)** — narrowly ahead of SQL and Excel — making the Python+SQL combination the highest-ROI stack for job seekers.
2. **Senior analysts earn ~2.9x entry level**: average salaries climb from Rp 6.8 jt (Entry) to Rp 11.5 jt (Mid) to Rp 19.7 jt (Senior) per month — the Mid→Senior jump is the steepest.
3. **Jakarta holds 58% of all postings (69/120), but 12% of roles are fully remote** — remote positions effectively open big-city salaries to candidates in lower-cost cities.

## 👤 Author

**Avatar Putra Sigit**
🔗 [linkedin.com/in/avatarputrasigit](https://linkedin.com/in/avatarputrasigit) · 🐙 [github.com/qurrrrsebastian-prog](https://github.com/qurrrrsebastian-prog)
