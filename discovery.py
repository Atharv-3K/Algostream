import pandas as pd

CSV_PATH = 'data/AAPL_data.csv'

print(f"--- Analyzing CSV file: {CSV_PATH} ---")
try:
    df = pd.read_csv(CSV_PATH)

    print("\n[1] First 5 rows of the raw data:")
    print(df.head())

    print("\n[2] Column names found by Pandas:")
    print(df.columns.tolist())

except Exception as e:
    print(f"\nAn error occurred: {e}")

print("\n--- Analysis Complete ---")