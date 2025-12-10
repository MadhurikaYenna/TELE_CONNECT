# ===========================
# validate.py
# ===========================
# Purpose: Validate loaded TeleConnect churn data in Supabase
# Checks:
# - No missing values in: tenure, MonthlyCharges, TotalCharges
# - Unique count of rows = original dataset
# - Row count matches Supabase table
# - All segments (tenure_group, monthly_charge_segment) exist
# - Contract codes are only {0, 1, 2}

import os
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv


# ------------------------------------------------------
# Supabase client
# ------------------------------------------------------
def get_supabase_client():
    load_dotenv()
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")

    if not url or not key:
        raise ValueError("❌ Missing SUPABASE_URL or SUPABASE_KEY in .env")

    return create_client(url, key)


# ------------------------------------------------------
# Validation logic
# ------------------------------------------------------
def validate_data(local_csv_path: str, table_name: str = "processed_churn_data"):
    # ---- Load local transformed CSV ----
    if not os.path.isabs(local_csv_path):
        local_csv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), local_csv_path))

    print(f"📂 Reading local CSV from: {local_csv_path}")

    if not os.path.exists(local_csv_path):
        print(f"❌ Local CSV not found at {local_csv_path}")
        return

    df_local = pd.read_csv(local_csv_path)
    # match what load.py does: lowercase columns
    df_local.columns = [c.lower() for c in df_local.columns]

    local_row_count = len(df_local)
    local_unique_customers = df_local["customerid"].nunique() if "customerid" in df_local.columns else None

    print(f"📊 Local CSV rows: {local_row_count}")
    if local_unique_customers is not None:
        print(f"🆔 Local unique customers: {local_unique_customers}")

    # ---- Load data from Supabase ----
    supabase = get_supabase_client()
    print(f"🌐 Fetching data from Supabase table: {table_name} ...")

    resp = supabase.table(table_name).select("*").execute()
    # for supabase-py v1: resp.data
    data = resp.data if hasattr(resp, "data") else resp.get("data", [])
    df_db = pd.DataFrame(data)

    db_row_count = len(df_db)
    db_unique_customers = df_db["customerid"].nunique() if "customerid" in df_db.columns else None

    print(f"📊 Supabase table rows: {db_row_count}")
    if db_unique_customers is not None:
        print(f"🆔 Supabase unique customers: {db_unique_customers}")

    print("\n================ VALIDATION SUMMARY ================\n")

    # 1️⃣ No missing in tenure, MonthlyCharges, TotalCharges
    print("1) Missing value check (tenure, monthlycharges, totalcharges)")
    required_cols = ["tenure", "monthlycharges", "totalcharges"]
    all_no_missing = True

    for col in required_cols:
        if col not in df_db.columns:
            print(f"   ❌ Column '{col}' is missing in Supabase table")
            all_no_missing = False
            continue

        missing = df_db[col].isna().sum()
        if missing == 0:
            print(f"   ✅ {col}: no missing values")
        else:
            print(f"   ❌ {col}: {missing} missing values")
            all_no_missing = False

    # 2️⃣ Unique count of rows = original dataset
    print("\n2) Unique customer count compared to original dataset")

    if local_unique_customers is not None and db_unique_customers is not None:
        if local_unique_customers == db_unique_customers:
            print(f"   ✅ Unique customers match: {local_unique_customers}")
        else:
            print(f"   ❌ Unique customers mismatch: local={local_unique_customers}, supabase={db_unique_customers}")
    else:
        print("   ℹ️ Could not compute unique customers (customerid column missing)")

    # 3️⃣ Row count matches Supabase table
    print("\n3) Row count match between local CSV and Supabase table")

    if local_row_count == db_row_count:
        print(f"   ✅ Row count matches: {local_row_count}")
    else:
        print(f"   ❌ Row count mismatch: local={local_row_count}, supabase={db_row_count}")

    # 4️⃣ All segments exist (tenure_group, monthly_charge_segment)
    print("\n4) Segment coverage checks")

    # Expected segments based on your feature engineering
    expected_tenure_segments = {"new", "regular", "loyal", "champion"}
    expected_charge_segments = {"low", "medium", "high"}

    # tenure_group
    if "tenure_group" in df_db.columns:
        tenure_vals = {str(x).strip().lower() for x in df_db["tenure_group"].dropna().unique()}
        missing_tenure = expected_tenure_segments - tenure_vals
        extra_tenure = tenure_vals - expected_tenure_segments

        print(f"   tenure_group present: {sorted(tenure_vals)}")
        if not missing_tenure:
            print("   ✅ All expected tenure_group segments present")
        else:
            print(f"   ❌ Missing tenure_group segments: {sorted(missing_tenure)}")
        if extra_tenure:
            print(f"   ⚠️ Unexpected tenure_group segments: {sorted(extra_tenure)}")
    else:
        print("   ❌ Column 'tenure_group' missing from Supabase table")

    # monthly_charge_segment
    if "monthly_charge_segment" in df_db.columns:
        charge_vals = {str(x).strip().lower() for x in df_db["monthly_charge_segment"].dropna().unique()}
        missing_charge = expected_charge_segments - charge_vals
        extra_charge = charge_vals - expected_charge_segments

        print(f"   monthly_charge_segment present: {sorted(charge_vals)}")
        if not missing_charge:
            print("   ✅ All expected monthly_charge_segment segments present")
        else:
            print(f"   ❌ Missing monthly_charge_segment segments: {sorted(missing_charge)}")
        if extra_charge:
            print(f"   ⚠️ Unexpected monthly_charge_segment segments: {sorted(extra_charge)}")
    else:
        print("   ❌ Column 'monthly_charge_segment' missing from Supabase table")

    # 5️⃣ Contract codes only {0, 1, 2}
    print("\n5) Contract type code validity (only {0,1,2})")

    if "contract_type_code" in df_db.columns:
        codes = set(df_db["contract_type_code"].dropna().unique())
        invalid_codes = {c for c in codes if c not in {0, 1, 2}}

        print(f"   contract_type_code values found: {sorted(codes)}")
        if not invalid_codes:
            print("   ✅ All contract_type_code values are in {0, 1, 2}")
        else:
            print(f"   ❌ Invalid contract_type_code values found: {sorted(invalid_codes)}")
    else:
        print("   ❌ Column 'contract_type_code' missing from Supabase table")

    print("\n================ END OF VALIDATION ================\n")


# ------------------------------------------------------
# Run as script
# ------------------------------------------------------
if __name__ == "__main__":
    # Path relative to scripts/ folder
    local_csv = os.path.join("..", "data", "staged", "churn_transformed.csv")
    validate_data(local_csv)
