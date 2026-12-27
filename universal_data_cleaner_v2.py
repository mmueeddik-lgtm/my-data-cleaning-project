
import pandas as pd
import numpy as np
import re
from pathlib import Path
from collections import Counter

# ============================================================
# 1. CONFIGURATION
# ============================================================

FILE_PATH = r"C:\Users\MRMPIXEL\Desktop\DATA CLEANING\Netflix Dataset.xlsx"

OUTPUT_PATH = Path(FILE_PATH).with_name(
    Path(FILE_PATH).stem + "_CLEANED.xlsx"
)

# Do not replace missing values with zero automatically.
# This can distort analytical results.

MISSING_VALUES = {
    "", "na", "n/a", "nan", "null",
    "none", "not available", "missing"
}

# Columns where original capitalization should be preserved.
PRESERVE_CASE = {
    "title", "description", "cast", "director",
    "show_id", "id", "email", "username",
    "product_code", "postal_code", "phone"
}

# ============================================================
# 2. STANDARDIZE COLUMN NAMES
# ============================================================

def clean_column_names(df):

    df = df.copy()

    new_columns = []

    for col in df.columns:

        name = str(col).strip().lower()

        name = re.sub(r"\s+", "_", name)
        name = re.sub(r"[^a-z0-9_]", "", name)
        name = re.sub(r"_+", "_", name)
        name = name.strip("_")

        if not name:
            name = "unnamed_column"

        new_columns.append(name)

    # Handle duplicate column names
    counts = {}

    unique_columns = []

    for col in new_columns:

        counts[col] = counts.get(col, 0) + 1

        if counts[col] == 1:
            unique_columns.append(col)
        else:
            unique_columns.append(
                f"{col}_{counts[col]}"
            )

    df.columns = unique_columns

    return df


# ============================================================
# 3. CLEAN TEXT AND MISSING VALUES
# ============================================================

def clean_text(df):

    df = df.copy()

    for col in df.columns:

        if (
            pd.api.types.is_object_dtype(df[col])
            or isinstance(df[col].dtype, pd.StringDtype)
        ):

            def clean_value(value):

                if not isinstance(value, str):
                    return value

                # Remove invisible characters
                value = value.replace("\u200b", "")
                value = value.replace("\ufeff", "")
                value = value.replace("\xa0", " ")

                # Remove unnecessary spaces
                value = re.sub(r"\s+", " ", value).strip()

                # Standardize missing values
                if value.casefold() in MISSING_VALUES:
                    return np.nan

                return value

            df[col] = df[col].map(clean_value)

    return df


# ============================================================
# 4. STANDARDIZE UPPERCASE AND LOWERCASE
# ============================================================

def standardize_text_case(df):

    df = df.copy()

    for col in df.columns:

        if col in PRESERVE_CASE:
            continue

        if not (
            pd.api.types.is_object_dtype(df[col])
            or isinstance(df[col].dtype, pd.StringDtype)
        ):
            continue

        values = df[col].dropna()

        if len(values) == 0:
            continue

        # Only standardize low-cardinality categorical columns.
        # Avoid changing long descriptions and free-text fields.
        unique_count = values.nunique()

        if unique_count > 50:
            continue

        # Group values ignoring capitalization.
        groups = {}

        for value in values:

            key = value.casefold()

            groups.setdefault(key, []).append(value)

        # Choose the most frequently occurring spelling.
        canonical_values = {}

        for key, variants in groups.items():

            canonical_values[key] = Counter(
                variants
            ).most_common(1)[0][0]

        df[col] = df[col].map(
            lambda x: canonical_values.get(
                x.casefold(), x
            ) if isinstance(x, str) else x
        )

    return df


# ============================================================
# 5. AUTOMATIC DATA TYPE DETECTION
# ============================================================

def detect_data_types(df):

    df = df.copy()

    for col in df.columns:

        if not (
            pd.api.types.is_object_dtype(df[col])
            or isinstance(df[col].dtype, pd.StringDtype)
        ):
            continue

        values = df[col].dropna()

        if len(values) == 0:
            continue

        col_lower = col.lower()

        # Protect identifiers and codes
        identifier_words = [
            "id", "code", "phone", "mobile",
            "zip", "postal", "account"
        ]

        if any(word in col_lower for word in identifier_words):
            continue

        # Detect date columns
        date_words = [
            "date", "timestamp", "datetime"
        ]

        if any(word in col_lower for word in date_words):

            parsed = pd.to_datetime(
                df[col],
                errors="coerce",
                format="mixed"
            )

            success_rate = (
                parsed.notna().sum() /
                df[col].notna().sum()
            )

            if success_rate >= 0.80:
                df[col] = parsed
                continue

        # Detect numeric columns
        numeric_text = (
            df[col]
            .astype("string")
            .str.replace(",", "", regex=False)
            .str.replace("$", "", regex=False)
            .str.replace("£", "", regex=False)
            .str.replace("€", "", regex=False)
        )

        numeric = pd.to_numeric(
            numeric_text,
            errors="coerce"
        )

        success_rate = (
            numeric.notna().sum() /
            df[col].notna().sum()
        )

        if success_rate >= 0.90:
            df[col] = numeric

    return df


# ============================================================
# 6. DETECT OUTLIERS USING IQR
# ============================================================

def detect_outliers(df):

    report = []

    for col in df.select_dtypes(
        include=np.number
    ).columns:

        values = df[col].dropna()

        if len(values) < 4:
            continue

        if values.nunique() <= 2:
            continue

        Q1 = values.quantile(0.25)
        Q3 = values.quantile(0.75)

        IQR = Q3 - Q1

        if IQR == 0:
            continue

        lower_limit = Q1 - 1.5 * IQR
        upper_limit = Q3 + 1.5 * IQR

        mask = (
            (df[col] < lower_limit) |
            (df[col] > upper_limit)
        )

        for index in df.index[mask]:

            report.append({
                "Column": col,
                "Row Index": index,
                "Value": df.loc[index, col],
                "Lower Limit": lower_limit,
                "Upper Limit": upper_limit
            })

    return pd.DataFrame(report)


# ============================================================
# 7. DETECT POSSIBLE INVALID NEGATIVE VALUES
# ============================================================

def detect_negative_values(df):

    report = []

    for col in df.select_dtypes(
        include=np.number
    ).columns:

        col_lower = col.lower()

        # Do not flag negative values in potentially valid
        # financial, temperature or balance fields.
        if any(word in col_lower for word in [
            "profit", "loss", "balance",
            "change", "temperature", "variance"
        ]):
            continue

        mask = df[col] < 0

        for index in df.index[mask]:

            report.append({
                "Column": col,
                "Row Index": index,
                "Value": df.loc[index, col],
                "Issue": "Negative numeric value - review"
            })

    return pd.DataFrame(report)


# ============================================================
# 8. DETECT DUPLICATE RECORDS
# ============================================================

def detect_duplicates(df):

    mask = df.duplicated(keep="first")

    duplicates = df.loc[mask].copy()

    return duplicates, int(mask.sum())


# ============================================================
# 9. DATA QUALITY PROFILE
# ============================================================

def create_data_profile(df):

    report = []

    for col in df.columns:

        report.append({

            "Column": col,

            "Data Type": str(df[col].dtype),

            "Total Rows": len(df),

            "Non Null Values": df[col].count(),

            "Missing Values": df[col].isna().sum(),

            "Missing Percentage": round(
                df[col].isna().mean() * 100, 2
            ),

            "Unique Values": df[col].nunique(),

            "Duplicate Values": (
                df[col].count() - df[col].nunique()
            )

        })

    return pd.DataFrame(report)


# ============================================================
# 10. MAIN DATA CLEANING FUNCTION
# ============================================================

def clean_dataset(original_df):

    df = original_df.copy()

    original_rows = len(df)
    original_columns = len(df.columns)

    # Step 1: Standardize headers
    df = clean_column_names(df)

    # Step 2: Remove completely empty rows
    df = df.dropna(how="all")

    # Step 3: Remove completely empty columns
    df = df.dropna(axis=1, how="all")

    # Step 4: Clean text and blanks
    df = clean_text(df)

    # Step 5: Standardize category capitalization
    df = standardize_text_case(df)

    # Step 6: Remove exact duplicate rows
    duplicates, duplicate_count = detect_duplicates(df)

    df = df.drop_duplicates()

    # Step 7: Convert data types
    df = detect_data_types(df)

    # Step 8: Detect outliers
    outliers = detect_outliers(df)

    # Step 9: Detect possible negative values
    negative_values = detect_negative_values(df)

    # Step 10: Generate quality profile
    profile = create_data_profile(df)

    # Step 11: Missing values report
    missing_report = profile[
        profile["Missing Values"] > 0
    ].copy()

    # Step 12: Generate summary
    summary = pd.DataFrame({

        "Metric": [
            "Original Rows",
            "Final Rows",
            "Original Columns",
            "Final Columns",
            "Duplicate Rows Removed",
            "Missing Cells Remaining",
            "Outlier Values Detected",
            "Possible Negative Values"
        ],

        "Value": [

            original_rows,
            len(df),

            original_columns,
            len(df.columns),

            duplicate_count,

            int(df.isna().sum().sum()),

            len(outliers),

            len(negative_values)

        ]

    })

    return (
        df,
        summary,
        profile,
        missing_report,
        duplicates,
        outliers,
        negative_values
    )


# ============================================================
# 11. PROCESS ALL EXCEL SHEETS
# ============================================================

def run_cleaner():

    file = Path(FILE_PATH)

    if not file.exists():
        raise FileNotFoundError(
            f"Excel file not found: {FILE_PATH}"
        )

    excel = pd.ExcelFile(FILE_PATH)

    with pd.ExcelWriter(
        OUTPUT_PATH,
        engine="openpyxl"
    ) as writer:

        for sheet_number, sheet in enumerate(
            excel.sheet_names, start=1
        ):

            print("\nProcessing:", sheet)

            data = pd.read_excel(
                excel,
                sheet_name=sheet
            )

            results = clean_dataset(data)

            (
                cleaned,
                summary,
                profile,
                missing,
                duplicates,
                outliers,
                negative_values
            ) = results

            # Create unique Excel sheet names
            prefix = f"S{sheet_number}"

            cleaned.to_excel(
                writer,
                sheet_name=f"{prefix}_Clean",
                index=False
            )

            summary.to_excel(
                writer,
                sheet_name=f"{prefix}_Summary",
                index=False
            )

            profile.to_excel(
                writer,
                sheet_name=f"{prefix}_Profile",
                index=False
            )

            missing.to_excel(
                writer,
                sheet_name=f"{prefix}_Missing",
                index=False
            )

            duplicates.to_excel(
                writer,
                sheet_name=f"{prefix}_Duplicates",
                index=False
            )

            outliers.to_excel(
                writer,
                sheet_name=f"{prefix}_Outliers",
                index=False
            )

            negative_values.to_excel(
                writer,
                sheet_name=f"{prefix}_Negative",
                index=False
            )

            print("Original rows:", len(data))
            print("Cleaned rows:", len(cleaned))
            print("Outliers detected:", len(outliers))
            print("Missing cells:", cleaned.isna().sum().sum())

    print("\n================================")
    print("CLEANING COMPLETED SUCCESSFULLY")
    print("Output:", OUTPUT_PATH)
    print("================================")


# ============================================================
# 12. RUN THE PROGRAM
# ============================================================

if __name__ == "__main__":
    run_cleaner()
