import yfinance as yf
import pandas as pd
import os

def download_historical_data(ticker, start_date, end_date, file_path):
    """
    Downloads historical stock data from Yahoo Finance and saves it to a CSV file.

    Args:
        ticker (str): The stock ticker symbol (e.g., 'AAPL').
        start_date (str): The start date in 'YYYY-MM-DD' format.
        end_date (str): The end date in 'YYYY-MM-DD' format.
        file_path (str): The path to save the CSV file.
    """
    print(f"Downloading data for {ticker} from {start_date} to {end_date}...")
    
    try:
        # Download the data using yfinance
        data = yf.download(ticker, start=start_date, end=end_date)
        
        if data.empty:
            print(f"No data found for {ticker}. It might be delisted or the ticker is incorrect.")
            return

        # Ensure the directory exists
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # Save the data to a CSV file
        data.to_csv(file_path)
        
        print(f"Successfully downloaded and saved data to {file_path}")
        print(f"Downloaded {len(data)} rows of data.")

    except Exception as e:
        print(f"An error occurred: {e}")

# --- Main execution block ---
if __name__ == "__main__":
    # Define the parameters for the data download
    TICKER_SYMBOL = 'AAPL'
    START_DATE = '2020-01-01'
    END_DATE = '2023-12-31'
    
    # Define the output path
    OUTPUT_CSV_PATH = f'data/{TICKER_SYMBOL}_data.csv'
    
    # Call the function to download the data
    download_historical_data(TICKER_SYMBOL, START_DATE, END_DATE, OUTPUT_CSV_PATH)