# In engine/backtester.py
import pandas as pd
import sqlalchemy
import uuid
import chromadb
from sentence_transformers import SentenceTransformer
from .core import Portfolio
from .agent import Agent
from .news_ingestor import NewsIngestor
from .data_provider import DataProvider

class Backtester:
    def __init__(self, start_date, end_date, initial_cash=100000.0):
        self.start_date = start_date
        self.end_date = end_date
        self.initial_cash = initial_cash
        self.engine = sqlalchemy.create_engine(f"postgresql://admin:password@localhost:5432/algostream")
        self.news_ingestor = NewsIngestor()
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        self.data_provider = DataProvider(self.engine)
        self.data = None
        self.trade_log = []
        self.performance_history = []

    def _prepare_knowledge_base(self, ticker):
        # ... (This method is the same as before)
        news_items = self.news_ingestor.fetch_news_for_ticker(ticker, self.start_date, self.end_date)
        if not news_items: print("No news found for this period. Agent will rely on persona only.")
        collection_name = f"news_{ticker.replace('.', '_')}_{uuid.uuid4().hex}"
        print(f"Building temporary knowledge base: {collection_name}")
        collection = self.chroma_client.get_or_create_collection(name=collection_name)
        if news_items:
            embeddings = self.embedding_model.encode(news_items)
            collection.add(embeddings=embeddings.tolist(), documents=news_items, ids=[f"news_{i}" for i in range(len(news_items))])
        return collection_name

    def _cleanup_knowledge_base(self, collection_name):
        # ... (This method is the same as before)
        print(f"Cleaning up temporary knowledge base: {collection_name}")
        self.chroma_client.delete_collection(name=collection_name)

    def _fetch_data(self, ticker):
        # ... (This method is the same as before)
        print(f"Fetching data for {ticker} from database...")
        query = sqlalchemy.text("""SELECT timestamp, price FROM market_data_ticks WHERE security_id = (SELECT id FROM securities WHERE ticker = :ticker) AND timestamp >= :start_date AND timestamp <= :end_date ORDER BY timestamp;""")
        params = {"ticker": ticker, "start_date": self.start_date, "end_date": self.end_date}
        with self.engine.connect() as conn:
            self.data = pd.read_sql(query, conn, params=params, index_col='timestamp', parse_dates=['timestamp'])
        if self.data.empty:
            raise ValueError(f"No data found for {ticker} in the database for the given date range.")

    def run(self, agent_persona: str, ticker: str):
        collection_name = None
        try:
            self.data_provider.ensure_data_is_available(ticker, self.start_date, self.end_date)
            collection_name = self._prepare_knowledge_base(ticker)

            portfolio = Portfolio(initial_cash=self.initial_cash)
            agent = Agent(persona=agent_persona, ticker=ticker, portfolio=portfolio, collection_name=collection_name)
            portfolio.on_trade = self._log_trade(portfolio.on_trade)
            self._fetch_data(ticker)

            for timestamp, row in self.data.iterrows():
                print(f"Simulating date: {timestamp.date()}...")
                market_data = {ticker: row['price'], 'timestamp': timestamp}

                decision_data = agent.get_reasoned_decision(market_data)
                agent.execute_decision(market_data, decision_data)

                portfolio.update_holdings_value({ticker: row['price']})
                self.performance_history.append({"date": timestamp.strftime('%Y-%m-%d'), "value": portfolio.total_value})

            return self._generate_report(portfolio)
        finally:
            if collection_name:
                self._cleanup_knowledge_base(collection_name)

    def _log_trade(self, original_on_trade):
        # ... (This method is the same as before)
        def decorated_on_trade(ticker, quantity, price, reason=""):
            original_on_trade(ticker, quantity, price, reason)
            current_timestamp = self.data.index[len(self.performance_history)] if len(self.performance_history) < len(self.data.index) else self.data.index[-1]
            trade = { "date": current_timestamp.strftime('%Y-%m-%d'), "ticker": ticker, "type": "BUY" if quantity > 0 else "SELL", "quantity": abs(quantity), "price": price, "reason": reason }
            self.trade_log.append(trade)
        return decorated_on_trade

    def _generate_report(self, portfolio):
        # ... (This method is the same as before)
        final_value = portfolio.total_value; profit_loss = final_value - self.initial_cash; profit_percent = (profit_loss / self.initial_cash) * 100
        if self.performance_history:
            history = pd.DataFrame(self.performance_history); history['peak'] = history['value'].cummax(); history['drawdown'] = (history['value'] - history['peak']) / history['peak']; max_drawdown = history['drawdown'].min() * 100
        else: max_drawdown = 0
        report = { "initial_portfolio_value": self.initial_cash, "final_portfolio_value": final_value, "profit_loss": profit_loss, "profit_percent": profit_percent, "max_drawdown_percent": max_drawdown, "history": self.performance_history, "trades": self.trade_log }
        return report