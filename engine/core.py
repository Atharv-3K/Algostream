# In engine/core.py
import pandas as pd
from abc import ABC, abstractmethod
from collections import defaultdict

class Portfolio:
    """
    Manages the state of our account: cash, positions, and total value.
    This class encapsulates all the logic for handling our assets.
    """
    def __init__(self, initial_cash=100000.0):
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions = defaultdict(float)  # {'TICKER': quantity}
        self.holdings_value = 0.0

    def update_holdings_value(self, current_prices):
        """Updates the total value of all held positions based on current market prices."""
        self.holdings_value = 0.0
        for ticker, quantity in self.positions.items():
            self.holdings_value += current_prices.get(ticker, 0) * quantity
    
    @property
    def total_value(self):
        """The total value of the portfolio (cash + holdings)."""
        return self.cash + self.holdings_value

    def on_trade(self, ticker, quantity, price, reason=""):
        """Updates cash and positions when a trade is executed."""
        trade_cost = quantity * price
        self.cash -= trade_cost
        self.positions[ticker] += quantity
        print(f"Executed trade: {'BUY' if quantity > 0 else 'SELL'} {abs(quantity)} {ticker} @ {price:.2f}")


class ITradingStrategy(ABC):
    """
    An interface for a trading strategy. This defines the contract that all
    our future strategies must follow. This is a brilliant example of Abstraction.
    """
    def __init__(self):
        self.portfolio = None
        self.ticker = None # Strategies should know their target ticker

    def set_portfolio(self, portfolio):
        """Assigns a portfolio to the strategy."""
        self.portfolio = portfolio

    @abstractmethod
    def on_market_tick(self, market_data):
        """
        This method is called for every new piece of market data (each day in our case).
        The core logic of the strategy will be implemented here.
        
        market_data (dict): A dictionary with current prices, e.g., {'AAPL': 150.00}
        """
        pass


class BuyAndHoldStrategy(ITradingStrategy):
    """
    A very simple test strategy that buys a security on the first day and
    holds it until the end. This is a concrete implementation of our interface.
    """
    def __init__(self, ticker):
        super().__init__()
        self.ticker = ticker
        self.invested = False

    def on_market_tick(self, market_data):
        if not self.invested and self.portfolio:
            price = market_data.get(self.ticker)
            if price:
                cash_available = self.portfolio.cash
                quantity_to_buy = cash_available // price
                
                if quantity_to_buy > 0:
                    self.portfolio.on_trade(self.ticker, quantity_to_buy, price, reason="Initial investment (Buy and Hold)")
                    self.invested = True