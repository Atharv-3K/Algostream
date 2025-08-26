# In debug_yfinance_news.py
import yfinance as yf
import json

TICKER = "GOOGL"

print(f"--- Fetching news data structure for {TICKER} from yfinance ---")
try:
    stock = yf.Ticker(TICKER)
    news_list = stock.news

    if news_list:
        print(f"\n[1] Successfully fetched {len(news_list)} news items.")
        print("\n[2] Here is the raw data for the FIRST news item:")
        # Pretty-print the first dictionary in the list to inspect its keys
        print(json.dumps(news_list[0], indent=2))
    else:
        print("\n[!] yfinance returned an empty list of news.")

except Exception as e:
    print(f"\nAn error occurred: {e}")

print("\n--- Analysis Complete ---")