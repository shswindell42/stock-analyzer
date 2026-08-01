from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
import asyncio
from app.database import (
    get_portfolio, 
    add_ticker, 
    remove_ticker, 
    get_all_analyses, 
    get_history,
    create_research_report,
    update_research_report,
    get_all_research_reports,
    get_research_report_by_id,
    delete_research_report
)
from app.scheduler import fetch_and_analyze_ticker, update_all_tickers
from app.research_workflow import run_research_workflow

router = APIRouter(prefix="/api")

class TickerPayload(BaseModel):
    ticker: str = Field(..., description="Stock ticker symbol (e.g. AAPL, TSLA)", min_length=1, max_length=10)

class ReportPayload(BaseModel):
    prompt: str = Field(..., description="Research prompt for stock analysis", min_length=3, max_length=1000)

@router.get("/portfolio")
async def read_portfolio():
    """
    Returns the list of stocks in the portfolio along with their 
    latest cached technical analysis metrics.
    """
    try:
        portfolio_data = get_all_analyses()
        return portfolio_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/portfolio")
async def create_ticker(payload: TickerPayload, background_tasks: BackgroundTasks):
    """
    Adds a new stock ticker to the portfolio database and immediately 
    spins off a background job to retrieve its analysis and history.
    """
    ticker = payload.ticker.strip().upper()
    
    # 1. Double check that we can load it from yfinance by testing a quick fetch 
    # but we can do it asynchronously in background to avoid API block.
    # We will add it to the portfolio first.
    success = add_ticker(ticker)
    if not success:
        # If it already exists, that's fine but let's notify the user
        return {"status": "exists", "message": f"{ticker} is already in your portfolio."}
        
    # Trigger immediate update in background task
    background_tasks.add_task(fetch_and_analyze_ticker, ticker)
    
    return {
        "status": "success", 
        "message": f"Successfully added {ticker} to portfolio. Fetching initial data in background."
    }

@router.delete("/portfolio/{ticker}")
async def delete_ticker(ticker: str):
    """
    Removes a stock ticker from the portfolio database along with 
    any cached analysis metrics and history.
    """
    ticker = ticker.strip().upper()
    success = remove_ticker(ticker)
    if not success:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found in portfolio.")
        
    return {"status": "success", "message": f"Successfully removed {ticker} from portfolio."}

@router.post("/portfolio/refresh")
async def trigger_refresh(background_tasks: BackgroundTasks):
    """
    Manually triggers the background update job to fetch fresh market data 
    for all tickers in the portfolio.
    """
    background_tasks.add_task(update_all_tickers, force=True)
    return {
        "status": "success", 
        "message": "Manual portfolio update triggered. Fetching latest market data in background."
    }

@router.get("/portfolio/{ticker}/history")
async def read_ticker_history(ticker: str):
    """
    Returns cached daily historical price and technical indicators 
    for plotting interactive timeline charts.
    """
    ticker = ticker.strip().upper()
    # Check if the ticker exists in the database
    portfolio = get_portfolio()
    tickers = [item['ticker'] for item in portfolio]
    if ticker not in tickers:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} is not part of your portfolio.")
        
    try:
        history_data = get_history(ticker)
        # If history cache is empty, try to trigger a fast fetch
        if not history_data:
            # Try to fetch it inline (blocking slightly but okay if cache missed)
            # Standard fast fetch
            success = await fetch_and_analyze_ticker(ticker)
            if success:
                history_data = get_history(ticker)
                
        return history_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load historical data for {ticker}: {e}")

# --- Research Reports API Endpoints ---

@router.get("/reports")
async def list_reports():
    """
    Retrieves all research reports previously run.
    """
    try:
        reports = get_all_research_reports()
        return reports
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load research reports: {e}")

@router.post("/reports")
async def create_report(payload: ReportPayload, background_tasks: BackgroundTasks):
    """
    Initiates a new stock research report, creating a database entry 
    and dispatching a background thread running the Microsoft Agent Framework SequentialWorkflow.
    """
    prompt = payload.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")
        
    try:
        report_id = create_research_report(prompt)
        # Kick off the background workflow thread
        background_tasks.add_task(run_research_workflow, report_id, prompt)
        
        return {
            "status": "success",
            "message": "Research report initiated.",
            "report": {
                "id": report_id,
                "prompt": prompt,
                "status": "PROCESSING"
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to initiate research report: {e}")

@router.get("/reports/{report_id}")
async def read_report(report_id: int):
    """
    Retrieves details and output content of a specific research report.
    """
    report = get_research_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail=f"Research report #{report_id} not found.")
    return report

@router.delete("/reports/{report_id}")
async def remove_report(report_id: int):
    """
    Deletes a research report from the database.
    """
    success = delete_research_report(report_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Research report #{report_id} not found.")
    return {"status": "success", "message": f"Successfully deleted report #{report_id}."}

