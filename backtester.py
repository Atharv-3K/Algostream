import pandas as pd
import sqlalchemy
from engine.core import Portfolio, BuyAndHoldStrategy

# --- Database Connection Details ---
DB_USER = 'admin'
DB_PASS = 'password'
DB_HOST = 'localhost'
DB_PORT = '5432'
DB_NAME = 'algostream'

class Backtester:
    """
    The main engine for running backtests. It connects the data, strategy,
    and portfolio together.
    """
    def __init__(self, start_date, end_date, initial_cash=100000.0):
        self.start_date = start_date
        self.end_date = end_date
        self.initial_cash = initial_cash
        self.engine = sqlalchemy.create_engine(f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")
        self.data = None
        self.portfolio = None
        self.strategy = None

    def _fetch_data(self, ticker):
        """Fetches historical price data from the database."""
        print(f"Fetching data for {ticker} from {self.start_date} to {self.end_date}...")
        query = sqlalchemy.text(f"""
            SELECT timestamp, price
            FROM market_data_ticks
            WHERE security_id = (SELECT id FROM securities WHERE ticker = '{ticker}')
              AND timestamp >= '{self.start_date}'
              AND timestamp <= '{self.end_date}'
            ORDER BY timestamp;
        """)
        
        with self.engine.connect() as conn:
            self.data = pd.read_sql(query, conn, index_col='timestamp', parse_dates=['timestamp'])
        
        if self.data.empty:
            raise ValueError(f"No data found for {ticker} in the given date range.")
            
        print(f"Data fetched successfully. {len(self.data)} rows found.")

    def run(self, strategy: BuyAndHoldStrategy):
        """Runs the backtest for a given strategy."""
        self.strategy = strategy
        self.portfolio = Portfolio(initial_cash=self.initial_cash)
        self.strategy.set_portfolio(self.portfolio)
        ticker = self.strategy.ticker
        
        self._fetch_data(ticker)
        
        print("\n--- Starting Backtest Simulation ---")
        
        # The main event loop
        for timestamp, row in self.data.iterrows():
            current_price = row['price']
            market_data = {ticker: current_price}
            
            # 1. Update portfolio holdings value based on the new price
            self.portfolio.update_holdings_value(market_data)
            
            # 2. Let the strategy act on the new market data
            self.strategy.on_market_tick(market_data)
            
            # (Optional) Log portfolio value daily
            # print(f"{timestamp.date()}: Portfolio Value = ${self.portfolio.total_value:,.2f}")
            
        print("--- Backtest Simulation Finished ---")
        self.report_results()

    def report_results(self):
        """Prints a summary of the backtest performance."""
        print("\n--- Backtest Performance Report ---")
        final_value = self.portfolio.total_value
        profit_loss = final_value - self.initial_cash
        profit_percent = (profit_loss / self.initial_cash) * 100
        
        print(f"Initial Portfolio Value: ${self.initial_cash:,.2f}")
        print(f"Final Portfolio Value:   ${final_value:,.2f}")
        print(f"Profit/Loss:             ${profit_loss:,.2f} ({profit_percent:.2f}%)")
        print("---------------------------------")


# --- Main execution block ---
if __name__ == "__main__":
    # Define the parameters for our backtest run
    TICKER = 'AAPL'
    START_DATE = '2020-01-01'
    END_DATE = '2023-12-31'
    INITIAL_CASH = 100000.0

    # 1. Instantiate our strategy
    # The engine works with any class that follows the ITradingStrategy "contract".
    # This is the power of OOP!
    strategy_to_test = BuyAndHoldStrategy(ticker_to_buy=TICKER)

    # 2. Instantiate the backtester
    backtester = Backtester(start_date=START_DATE, end_date=END_DATE, initial_cash=INITIAL_CASH)

    # 3. Run the backtest
    backtester.run(strategy=strategy_to_test)