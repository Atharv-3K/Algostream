import pandas as pd
import sqlalchemy
from sqlalchemy.exc import IntegrityError

# --- Database Connection Details ---
DB_USER = 'admin'
DB_PASS = 'password'
DB_HOST = 'localhost'
DB_PORT = '5432'
DB_NAME = 'algostream'

# --- File Details ---
TICKER_SYMBOL = 'AAPL'
CSV_PATH = f'data/{TICKER_SYMBOL}_data.csv'

def load_data():
    """Reads a malformed CSV, cleans it robustly, and loads it into the database."""
    engine = sqlalchemy.create_engine(f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

    try:
        with engine.connect() as conn:
            # 1. Ensure the security exists in the 'securities' table
            print(f"Ensuring security '{TICKER_SYMBOL}' exists...")
            try:
                conn.execute(sqlalchemy.text(f"INSERT INTO securities (ticker, name, type) VALUES ('{TICKER_SYMBOL}', 'Apple Inc.', 'stock');"))
                conn.commit()
                print(f"'{TICKER_SYMBOL}' inserted into securities table.")
            except IntegrityError:
                conn.rollback()
                print(f"'{TICKER_SYMBOL}' already exists in securities table.")
            
            result = conn.execute(sqlalchemy.text(f"SELECT id FROM securities WHERE ticker = '{TICKER_SYMBOL}'"))
            security_id = result.scalar_one()

            # 2. Robustly read and CLEAN the CSV data
            print(f"Reading and cleaning data from {CSV_PATH}...")
            
            column_names = ['Date', 'Close', 'High', 'Low', 'Open', 'Volume']
            df = pd.read_csv(CSV_PATH, skiprows=2, header=None, names=column_names)
            
            df.rename(columns={'Date': 'timestamp', 'Close': 'price', 'Volume': 'volume'}, inplace=True)
            df['security_id'] = security_id
            df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True, errors='coerce')
            df['price'] = pd.to_numeric(df['price'], errors='coerce')
            df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
            df.dropna(inplace=True)
            df_to_load = df[['timestamp', 'security_id', 'price', 'volume']]
            print(f"Cleaned data successfully. {len(df_to_load)} rows prepared for loading.")

            # 4. Load the data into the database
            last_timestamp_in_db = pd.read_sql(f"SELECT max(timestamp) FROM market_data_ticks WHERE security_id={security_id}", conn).iloc[0,0]
            if pd.notna(last_timestamp_in_db):
                df_to_load = df_to_load[df_to_load['timestamp'] > last_timestamp_in_db]
            
            if not df_to_load.empty:
                print(f"Loading {len(df_to_load)} new rows into 'market_data_ticks'...")
                df_to_load.to_sql('market_data_ticks', con=conn, if_exists='append', index=False)
                
                # --- THIS IS THE CRITICAL FIX ---
                conn.commit()
                # --------------------------------
                
                print("New rows loaded and committed successfully.")
            else:
                print("No new data to load. Database is already up-to-date.")
            
            print("\nData loading complete. Phase 1 is officially done!")

    except Exception as e:
        print(f"An error occurred during data loading: {e}")

if __name__ == "__main__":
    load_data()