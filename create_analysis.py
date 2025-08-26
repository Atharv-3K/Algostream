# In create_analysis.py
import os
import json
import time
import uuid
from datetime import date
from dotenv import load_dotenv

import pandas as pd
import sqlalchemy
import chromadb
from sentence_transformers import SentenceTransformer

from engine.agent import Agent
from engine.core import Portfolio
from engine.data_provider import DataProvider
from engine.news_ingestor import NewsIngestor

def run_analysis(ticker: str, start_date_str: str, end_date_str: str, agent_persona: str):
    """
    Performs the slow, offline analysis by calling the LLM for each day
    and saves the REAL decisions to a file.
    """
    print("--- Starting Offline AI Analysis ---")
    
    # --- Setup ---
    start_date = date.fromisoformat(start_date_str)
    end_date = date.fromisoformat(end_date_str)
    
    engine = sqlalchemy.create_engine(f"postgresql://admin:password@localhost:5432/algostream")
    data_provider = DataProvider(engine)
    news_ingestor = NewsIngestor()
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    chroma_client = chromadb.PersistentClient(path="./chroma_db")
    collection_name = None

    try:
        # --- Data Preparation ---
        print(f"Preparing data for {ticker}...")
        data_provider.ensure_data_is_available(ticker, start_date, end_date)
        
        query = sqlalchemy.text("""SELECT timestamp, price FROM market_data_ticks WHERE security_id = (SELECT id FROM securities WHERE ticker = :ticker) AND timestamp >= :start_date AND timestamp <= :end_date ORDER BY timestamp;""")
        params = {"ticker": ticker, "start_date": start_date, "end_date": end_date}
        with engine.connect() as conn:
            price_data = pd.read_sql(query, conn, params=params, index_col='timestamp', parse_dates=['timestamp'])

        # --- Knowledge Base Preparation (Logic moved here from Backtester) ---
        news_items = news_ingestor.fetch_news_for_ticker(ticker, start_date, end_date)
        if not news_items: print("No news found for this period. Agent will rely on persona only.")
        
        collection_name = f"news_{ticker.replace('.', '_')}_{uuid.uuid4().hex}"
        print(f"Building temporary knowledge base: {collection_name}")
        collection = chroma_client.get_or_create_collection(name=collection_name)
        if news_items:
            embeddings = embedding_model.encode(news_items)
            collection.add(embeddings=embeddings.tolist(), documents=news_items, ids=[f"news_{i}" for i in range(len(news_items))])
        
        # --- Initialize Agent ---
        live_portfolio = Portfolio(initial_cash=100000.0) 
        agent = Agent(persona=agent_persona, ticker=ticker, portfolio=live_portfolio, collection_name=collection_name)
        
        # --- Analysis Loop with REAL AI Calls ---
        decisions = []
        for timestamp, row in price_data.iterrows():
            print(f"Analyzing date: {timestamp.date()}...")
            market_data = {ticker: row['price'], 'timestamp': timestamp}
            
            decision_data = agent.get_reasoned_decision(market_data)
            
            if decision_data:
                print(f"  > AI Decision: {decision_data.get('decision')} | Reason: {decision_data.get('reason')}")
                decisions.append({
                    "date": timestamp.strftime('%Y-%m-%d'),
                    "decision": decision_data.get('decision'),
                    "reason": decision_data.get('reason')
                })
                # Execute the trade on our dummy portfolio to update its state for the next day's prompt
                agent.execute_decision(market_data, decision_data)
            
            time.sleep(1.1)
            
    finally:
        # --- Cleanup Knowledge Base ---
        if collection_name:
            print(f"Cleaning up temporary knowledge base: {collection_name}")
            chroma_client.delete_collection(name=collection_name)

    # --- Save Analysis to File ---
    output_dir = "analysis_results"
    os.makedirs(output_dir, exist_ok=True)
    filename = f"{output_dir}/{ticker}_{start_date_str}_{end_date_str}.json"
    
    with open(filename, 'w') as f:
        json.dump(decisions, f, indent=2)
            
    print(f"\n--- Analysis complete. Decisions saved to {filename} ---")


if __name__ == "__main__":
    load_dotenv()
    # --- Configuration for the Analysis Run ---
    TICKER_TO_ANALYZE = "TSLA"

    # --- CRITICAL: Use a RECENT date range for yfinance news ---
    # Since today is Aug 21, 2025, this range from the last few weeks is perfect.
    START_DATE = "2025-08-01"
    END_DATE = "2025-08-20"

    PERSONA = "You are a short-term swing trader. You are looking for opportunities based on recent news and price momentum. You buy on positive news and sell on negative news."

    run_analysis(TICKER_TO_ANALYZE, START_DATE, END_DATE, PERSONA)