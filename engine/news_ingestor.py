# In engine/news_ingestor.py
import yfinance as yf
from datetime import date

class NewsIngestor:
    """
    A service to fetch and correctly parse recent financial news using the yfinance library.
    """
    def __init__(self):
        pass # No API key needed

    def fetch_news_for_ticker(self, ticker: str, start_date: date, end_date: date):
        """
        Fetches recent news headlines and summaries for a specific ticker.
        """
        print(f"Fetching recent news for {ticker} from Yahoo Finance...")

        try:
            stock = yf.Ticker(ticker)
            news_list = stock.news

            if not news_list:
                print("yfinance returned 0 news articles.")
                return []

            news_items = []
            for item in news_list:
                # --- THIS IS THE CORRECTED PARSING LOGIC ---
                # We check if 'content' exists, then get the title and summary from it.
                content = item.get('content')
                if content:
                    title = content.get('title', '')
                    summary = content.get('summary', '')
                    # We combine title and summary for the best context
                    if title and summary:
                        news_items.append(f"{title}. {summary}")
                    elif title:
                        news_items.append(title)
            # ---------------------------------------------

            if not news_items:
                print("Could not parse any valid news items from the yfinance response.")
            else:
                print(f"Successfully parsed {len(news_items)} news articles from yfinance.")

            return news_items

        except Exception as e:
            print(f"An error occurred while fetching or parsing news from yfinance: {e}")
            return []