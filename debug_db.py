import pandas as pd
import sqlalchemy

# --- Database Connection Details ---
DB_USER = 'admin'
DB_PASS = 'password'
DB_HOST = 'localhost'
DB_PORT = '5432'
DB_NAME = 'algostream'

def debug_database():
    """Connects to the DB and runs diagnostic queries."""
    engine = sqlalchemy.create_engine(f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

    print("--- Running Database Diagnostics ---")

    try:
        with engine.connect() as conn:
            print("\n[1] Checking 'securities' table...")
            securities_df = pd.read_sql("SELECT * FROM securities;", conn)
            print(securities_df)

            print("\n[2] Checking total rows in 'market_data_ticks'...")
            count = pd.read_sql("SELECT COUNT(*) FROM market_data_ticks;", conn).iloc[0,0]
            print(f"Total rows found: {count}")

            print("\n[3] Checking date ranges in 'market_data_ticks'...")
            date_range_df = pd.read_sql("""
                SELECT security_id, MIN(timestamp) as min_date, MAX(timestamp) as max_date, COUNT(*) as row_count
                FROM market_data_ticks
                GROUP BY security_id;
            """, conn)
            print(date_range_df)

            print("\n[4] Running the exact backtester query to see what it returns...")
            ticker = 'AAPL'
            start_date = '2020-01-01'
            end_date = '2023-12-31'
            query = sqlalchemy.text(f"""
                SELECT timestamp, price
                FROM market_data_ticks
                WHERE security_id = (SELECT id FROM securities WHERE ticker = '{ticker}')
                  AND timestamp >= '{start_date}'
                  AND timestamp <= '{end_date}'
                ORDER BY timestamp;
            """)
            backtest_data_df = pd.read_sql(query, conn)
            print(f"Query for backtester returned {len(backtest_data_df)} rows.")

    except Exception as e:
        print(f"\nAn error occurred: {e}")

if __name__ == "__main__":
    debug_database()