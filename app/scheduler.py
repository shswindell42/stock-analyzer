from app.database import get_portfolio_out_of_sync
import asyncio
import logging
import yfinance as yf
from datetime import datetime
import pandas as pd
from app.database import get_portfolio, save_analysis, save_history
from app.indicators import generate_signals
from app.agents import get_indicator_summary, get_bull_bear_case

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scheduler")

# Simple mapping for popular stock tickers to keep it robust and fast
POPULAR_COMPANIES = {
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corp.",
    "GOOGL": "Alphabet Inc.",
    "GOOG": "Alphabet Inc.",
    "NVDA": "NVIDIA Corp.",
    "TSLA": "Tesla Inc.",
    "AMZN": "Amazon.com Inc.",
    "META": "Meta Platforms Inc.",
    "NFLX": "Netflix Inc.",
    "AMD": "Advanced Micro Devices",
    "INTC": "Intel Corp.",
    "QCOM": "Qualcomm Inc.",
    "AVGO": "Broadcom Inc.",
    "PYPL": "PayPal Holdings",
    "COIN": "Coinbase Global",
    "BABA": "Alibaba Group",
    "SPY": "SPDR S&P 500 ETF",
    "QQQ": "Invesco QQQ Trust"
}

# Semaphore to prevent making too many concurrent yfinance requests
YF_SEMAPHORE = asyncio.Semaphore(2)

async def fetch_and_analyze_ticker(ticker: str) -> bool:
    """
    Fetches historical stock data, calculates technical signals, 
    and saves the results to the database cache.
    """
    ticker = ticker.strip().upper()
    logger.info(f"Starting analysis for ticker: {ticker}")
    
    async with YF_SEMAPHORE:
        try:
            # We run the blocking yfinance calls in an executor to prevent blocking the event loop
            ticker_obj = await asyncio.to_thread(yf.Ticker, ticker)
            
            # Fetch 1 year of daily history to ensure moving averages are steady and stable
            df = await asyncio.to_thread(ticker_obj.history, period="1y", interval="1d")
            
            if df.empty or len(df) < 50:
                logger.warning(f"Ticker {ticker} returned no or insufficient data (len={len(df)})")
                return False
                
            # Fetch company info dictionary containing metadata and corporate fundamentals
            try:
                info = await asyncio.to_thread(lambda: ticker_obj.info)
            except Exception:
                info = {}
                
            company_name = info.get("longName") if info else None
            if not company_name:
                company_name = POPULAR_COMPANIES.get(ticker, ticker)
            
            # Extract corporate fundamentals safely from info dictionary
            profit_margin = info.get("profitMargins") if info else None
            earnings_growth = info.get("earningsGrowth") if info else None
            revenue_growth = info.get("revenueGrowth") if info else None
            
            # Extract daily price indicators from history df
            current_price = float(df['Close'].iloc[-1])
            prev_close = float(df['Close'].iloc[-2]) if len(df) > 1 else current_price
            daily_change = current_price - prev_close
            daily_change_percent = (daily_change / prev_close) * 100 if prev_close != 0 else 0.0
            
            # Volume and 52-week data
            volume = int(df['Volume'].iloc[-1])
            fifty_two_week_high = float(df['Close'].max())
            fifty_two_week_low = float(df['Close'].min())
            
            # Generate technical analysis and signals
            ta_results = generate_signals(df)
            
            # Call AI agents to perform technical summary and bull/bear research in parallel 
            agent_summary_task = asyncio.to_thread(get_indicator_summary, ticker, ta_results)
            agent_bull_bear_task = asyncio.to_thread(get_bull_bear_case, ticker, company_name)
            
            agent_summary, agent_bull_bear = await asyncio.gather(
                agent_summary_task,
                agent_bull_bear_task
            )
            
            # Build database update payload
            analysis_payload = {
                "ticker": ticker,
                "company_name": company_name,
                "current_price": current_price,
                "daily_change": daily_change,
                "daily_change_percent": daily_change_percent,
                "volume": volume,
                "fifty_two_week_high": fifty_two_week_high,
                "fifty_two_week_low": fifty_two_week_low,
                "sma_20": ta_results["sma_20"],
                "sma_50": ta_results["sma_50"],
                "sma_signal": ta_results["sma_signal"],
                "rsi_14": ta_results["rsi_14"],
                "rsi_signal": ta_results["rsi_signal"],
                "macd": ta_results["macd"],
                "macd_signal": ta_results["macd_signal"],
                "macd_hist": ta_results["macd_hist"],
                "macd_signal_type": ta_results["macd_signal_type"],
                "summary_signal": ta_results["summary_signal"],
                "profit_margin": profit_margin,
                "earnings_growth": earnings_growth,
                "revenue_growth": revenue_growth,
                "agent_summary": agent_summary,
                "agent_bull_bear": agent_bull_bear,
                "updated_at": datetime.now().isoformat()
            }
            
            # Save analysis results
            await asyncio.to_thread(save_analysis, analysis_payload)
            
            # Prepare and save history records for charts (e.g. last 180 entries)
            history_df = ta_results["history_df"]
            history_records = []
            for date_idx, row in history_df.iterrows():
                # Formats date as YYYY-MM-DD
                date_str = date_idx.strftime("%Y-%m-%d") if isinstance(date_idx, pd.Timestamp) else str(date_idx)[:10]
                history_records.append({
                    "date": date_str,
                    "close": float(row['Close']),
                    "sma_20": None if pd.isna(row['SMA_20']) else float(row['SMA_20']),
                    "sma_50": None if pd.isna(row['SMA_50']) else float(row['SMA_50']),
                    "rsi": None if pd.isna(row['RSI_14']) else float(row['RSI_14'])
                })
                
            await asyncio.to_thread(save_history, ticker, history_records)
            
            logger.info(f"Successfully processed ticker {ticker}: {ta_results['summary_signal']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to analyze ticker {ticker}: {e}", exc_info=True)
            return False

async def update_all_tickers(force=False) -> int:
    """
    Fetches all tickers in the portfolio database and updates them.
    Returns the number of successfully updated tickers.
    """
    logger.info("Starting background portfolio refresh job...")
    if force:
        portfolio = await asyncio.to_thread(get_portfolio)
    else:
        portfolio = await asyncio.to_thread(get_portfolio_out_of_sync)
        
    if not portfolio:
        logger.info("No tickers found in portfolio database.")
        return 0
        
    success_count = 0
    for stock in portfolio:
        ticker = stock['ticker']
        success = await fetch_and_analyze_ticker(ticker)
        if success:
            success_count += 1
            
        # Modest rate-limiting delay between tickers to avoid Yahoo Finance blocks
        await asyncio.sleep(1.0)
        
    logger.info(f"Finished portfolio refresh job. Successfully updated {success_count}/{len(portfolio)} tickers.")
    return success_count

# Background loop controller
class PortfolioScheduler:
    def __init__(self, interval_seconds: int = 900):  # Default 15 minutes
        self.interval_seconds = interval_seconds
        self.is_running = False
        self._task = None

    async def start(self):
        """Starts the background loop."""
        if self.is_running:
            return
        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("Background portfolio scheduler task started.")

    async def stop(self):
        """Stops the background loop."""
        if not self.is_running:
            return
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Background portfolio scheduler task stopped.")

    async def _run_loop(self):
        """Infinite loop for scheduler."""
        # Initial run on startup (wait a few seconds to let FastAPI launch fully)
        await asyncio.sleep(2.0)
        while self.is_running:
            try:
                await update_all_tickers()
            except Exception as e:
                logger.error(f"Error in background scheduler iteration: {e}")
            
            # Wait for next interval
            logger.info(f"Background scheduler sleeping for {self.interval_seconds} seconds.")
            await asyncio.sleep(self.interval_seconds)

# Singleton scheduler instance
scheduler = PortfolioScheduler(interval_seconds=900)
