# In engine/data_provider.py
import yfinance as yf # Keep for Ticker info
import pandas as pd
import sqlalchemy
from sqlalchemy.exc import IntegrityError
from datetime import date
import os
import requests

class DataProvider:
    def __init__(self, engine):
        self.engine = engine
        self.fmp_api_key = os.getenv("FMP_API_KEY")
        if not self.fmp_api_key:
            raise ValueError("FMP_API_KEY environment variable not set.")

    def _get_security_id(self, ticker, conn):
        # ... (This function is correct and remains the same)
        select_query = sqlalchemy.text("SELECT id FROM securities WHERE ticker = :ticker")
        result = conn.execute(select_query, {"ticker": ticker}).scalar_one_or_none()
        if result: return result
        
        print(f"Ticker {ticker} not found in database. Fetching info...")
        stock_info = yf.Ticker(ticker).info
        name = stock_info.get('longName', ticker)
        sec_type = stock_info.get('quoteType', 'EQUITY').lower()

        insert_query = sqlalchemy.text("INSERT INTO securities (ticker, name, type) VALUES (:ticker, :name, :type) RETURNING id")
        params = {"ticker": ticker, "name": name, "type": sec_type}
        
        try:
            result = conn.execute(insert_query, params).scalar_one()
            conn.commit()
            print(f"Inserted {ticker} into securities table with ID {result}.")
            return result
        except IntegrityError:
            conn.rollback()
            return conn.execute(select_query, {"ticker": ticker}).scalar_one()

    def ensure_data_is_available(self, ticker: str, start_date: date, end_date: date):
        print(f"Ensuring data is available for {ticker} from {start_date} to {end_date} using FMP...")
        with self.engine.connect() as conn:
            security_id = self._get_security_id(ticker, conn)
            
            # Check if we have data up to the required end date
            last_date_query = sqlalchemy.text("SELECT MAX(timestamp) FROM market_data_ticks WHERE security_id = :security_id")
            last_date_in_db = conn.execute(last_date_query, {"security_id": security_id}).scalar_one_or_none()

            if not last_date_in_db or pd.to_datetime(last_date_in_db).date() < end_date:
                print("Database is missing required data. Fetching from FMP...")
                
                # FMP historical data endpoint
                url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}"
                params = {
                    "from": start_date.isoformat(),
                    "to": end_date.isoformat(),
                    "apikey": self.fmp_api_key
                }
                
                response = requests.get(url, params=params)
                response.raise_for_status()
                data = response.json().get('historical', [])

                if not data:
                    raise ValueError(f"FMP failed to return any data for {ticker} in the specified range.")

                df = pd.DataFrame(data)
                df.rename(columns={'date': 'timestamp', 'adjClose': 'price', 'volume': 'volume'}, inplace=True)
                df['security_id'] = security_id
                df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
                
                # Keep only the columns that match our database table
                df_to_load = df[['timestamp', 'security_id', 'price', 'volume']]
                
                # A simple way to avoid inserting duplicate dates
                if last_date_in_db:
                    df_to_load = df_to_load[df_to_load['timestamp'] > last_date_in_db]

                if not df_to_load.empty:
                    print(f"Loading {len(df_to_load)} new rows of {ticker} data into database...")
                    df_to_load.to_sql('market_data_ticks', con=conn, if_exists='append', index=False)
                    conn.commit()
                    print("Data loaded successfully.")
                else:
                    print("No new data to load.")
            else:
                print("Required data is already in the database.")