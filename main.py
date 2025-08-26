import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import date
from fastapi.middleware.cors import CORSMiddleware
from engine.backtester import Backtester

app = FastAPI(
    title="AlgoStream API",
    description="API for running and managing algorithmic trading backtests."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class BacktestRequest(BaseModel):
    ticker: str
    start_date: date
    end_date: date
    initial_cash: float = 100000.0
    agent_persona: str # Add persona back to the request

@app.post("/backtest/")
def run_backtest(request: BacktestRequest):
    try:
        backtester = Backtester(
            start_date=request.start_date,
            end_date=request.end_date,
            initial_cash=request.initial_cash
        )
        results = backtester.run(agent_persona=request.agent_persona, ticker=request.ticker)
        return results
    except Exception as e:
        # ... (error handling is the same)
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")