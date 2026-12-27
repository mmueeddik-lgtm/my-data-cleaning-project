# my-data-cleaning-project

End-to-end data cleaning project transforming raw, messy Netflix data into a structured, analysis-ready dataset using **Python**, **Pandas**, and **NumPy**[cite: 2].

## Overview

This repository demonstrates a practical data preparation workflow:
- Inspecting raw catalog records for structural and formatting issues
- Cleaning missing values, duplicates, and inconsistent fields
- Exporting a verified dataset ready for exploratory data analysis (EDA), SQL loading, or BI dashboards

## Repository Structure

```text
my-data-cleaning-project/
├── data/
│   ├── netflix_titles_raw.csv        # Unclean / raw Netflix dataset
│   └── netflix_titles_cleaned.csv    # Cleaned, analysis-ready output
├── cleaning_script.py                # Python cleaning pipeline (Pandas & NumPy)
└── README.md
```

> Adjust the filenames above to match the exact files you uploaded.

## Cleaning Workflow

- **Data Audit:** Checked column types, shapes, null counts, and duplicate entries.
- **Missing Value Handling:** Addressed incomplete metadata (such as directors, cast, countries, ratings, or durations) using explicit placeholders or rules suited to downstream analysis.
- **Deduplication:** Removed exact and near-duplicate title records.
- **Standardization & Formatting:** Parsed date fields consistently, trimmed whitespace, normalized text casing, and separated multi-value fields where needed.
- **Validation:** Verified row counts, non-null constraints, and expected value ranges after export.

## Tech Stack

- **Python**
- **Pandas** (data manipulation, filtering, deduplication, exports)
- **NumPy** (array/missing-value operations and numerical checks)

## How to Run

1. Clone the repository:
   ```bash
   git clone [https://github.com/mmueeddik-lgtm/my-data-cleaning-project.git](https://github.com/mmueeddik-lgtm/my-data-cleaning-project.git)
   cd my-data-cleaning-project
   ```
2. Install dependencies:
   ```bash
   pip install pandas numpy
   ```
3. Run the cleaning script (or notebook):
   ```bash
   python cleaning_script.py
   ```

## Author

**mmueeddik-lgtm** — [GitHub Profile](https://github.com/mmueeddik-lgtm)[cite: 2]
