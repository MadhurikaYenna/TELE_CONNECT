# ===========================
# load.py (fixed version)
# ===========================
# Purpose: Load transformed Teleconnect dataset into Supabase

import os
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv

# Initialize Supabase client
def get_supabase_client():
    load_dotenv()
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")

    if not url or not key:
        raise ValueError("❌ Missing SUPABASE_URL or SUPABASE_KEY in .env")

    return create_client(url, key)

# ------------------------------------------------------
# Load CSV data into Supabase table
# ------------------------------------------------------
def load_to_supabase(staged_path: str, table_name: str = "processed_churn_data"):

    if not os.path.isabs(staged_path):
        staged_path = os.path.abspath(os.path.join(os.path.dirname(__file__), staged_path))

    print(f"🔍 Looking for data file at: {staged_path}")

    if not os.path.exists(staged_path):
        print(f"❌ Error: File not found at {staged_path}")
        print("ℹ️ Run transform.py first to create the CSV")
        return

    supabase = get_supabase_client()

    df = pd.read_csv(staged_path)
    df.columns = [c.lower() for c in df.columns]  # ensure lowercase

    total_rows = len(df)
    batch_size = 50

    print(f"📊 Loading {total_rows} rows into '{table_name}'...")

    for i in range(0, total_rows, batch_size):
        batch = df.iloc[i:i + batch_size].copy()
        batch = batch.where(pd.notnull(batch), None)
        records = batch.to_dict("records")

        try:
            supabase.table(table_name).insert(records).execute()
            end = min(i + batch_size, total_rows)
            print(f"✅ Inserted rows {i+1}-{end} of {total_rows}")
        except Exception as e:
            print(f"⚠️ Error in batch {i//batch_size + 1}: {e}")

    print(f"🎯 Finished loading data into '{table_name}'.")

# ------------------------------------------------------
# Run as script
# ------------------------------------------------------
if __name__ == "__main__":
    staged_csv_path = os.path.join("..", "data", "staged", "churn_transformed.csv")
    load_to_supabase(staged_csv_path)