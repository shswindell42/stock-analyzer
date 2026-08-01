import sqlite3
import os
import json
from datetime import datetime, timedelta

DB_PATH = "stock_analyzer.db"

def get_db_connection():
    # print(f"DEBUG: Connecting to {DB_PATH}") # Debug statement
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema if it doesn't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Portfolio Tickers Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS portfolio (
            ticker TEXT PRIMARY KEY,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 2. Technical Analysis Cache Table (including Corporate Fundamentals)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_cache (
            ticker TEXT PRIMARY KEY,
            company_name TEXT,
            current_price REAL,
            daily_change REAL,
            daily_change_percent REAL,
            volume INTEGER,
            fifty_two_week_high REAL,
            fifty_two_week_low REAL,
            sma_20 REAL,
            sma_50 REAL,
            sma_signal TEXT,
            rsi_14 REAL,
            rsi_signal TEXT,
            macd REAL,
            macd_signal REAL,
            macd_hist REAL,
            macd_signal_type TEXT,
            summary_signal TEXT,
            profit_margin REAL,
            earnings_growth REAL,
            revenue_growth REAL,
            agent_summary TEXT,
            agent_bull_bear TEXT,
            updated_at TIMESTAMP,
            FOREIGN KEY (ticker) REFERENCES portfolio(ticker) ON DELETE CASCADE
        )
    """)
    
    # Check and migrate columns dynamically for existing databases
    cursor.execute("PRAGMA table_info(analysis_cache)")
    existing_columns = [row[1] for row in cursor.fetchall()]
    
    if "profit_margin" not in existing_columns:
        cursor.execute("ALTER TABLE analysis_cache ADD COLUMN profit_margin REAL")
        print("Database Migration: Added column profit_margin to analysis_cache.")
    if "earnings_growth" not in existing_columns:
        cursor.execute("ALTER TABLE analysis_cache ADD COLUMN earnings_growth REAL")
        print("Database Migration: Added column earnings_growth to analysis_cache.")
    if "revenue_growth" not in existing_columns:
        cursor.execute("ALTER TABLE analysis_cache ADD COLUMN revenue_growth REAL")
        print("Database Migration: Added column revenue_growth to analysis_cache.")
    if "agent_summary" not in existing_columns:
        cursor.execute("ALTER TABLE analysis_cache ADD COLUMN agent_summary TEXT")
        print("Database Migration: Added column agent_summary to analysis_cache.")
    if "agent_bull_bear" not in existing_columns:
        cursor.execute("ALTER TABLE analysis_cache ADD COLUMN agent_bull_bear TEXT")
        print("Database Migration: Added column agent_bull_bear to analysis_cache.")
    
    # 3. Price History Cache Table (for charts)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS history_cache (
            ticker TEXT,
            date TEXT,
            close REAL,
            sma_20 REAL,
            sma_50 REAL,
            rsi REAL,
            PRIMARY KEY (ticker, date),
            FOREIGN KEY (ticker) REFERENCES portfolio(ticker) ON DELETE CASCADE
        )
    """)
    
    # 4. Research Reports Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS research_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prompt TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'PROCESSING',
            content TEXT,
            error TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    """)
    
    # Insert some default tickers if portfolio is empty
    cursor.execute("SELECT COUNT(*) FROM portfolio")
    if cursor.fetchone()[0] == 0:
        default_tickers = ["AAPL", "MSFT", "GOOGL", "NVDA", "TSLA"]
        for ticker in default_tickers:
            cursor.execute("INSERT INTO portfolio (ticker) VALUES (?)", (ticker,))
            
    conn.commit()
    conn.close()

def get_portfolio():
    """Retrieves all stock tickers currently in the portfolio."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT ticker, added_at FROM portfolio ORDER BY ticker ASC")
    rows = cursor.fetchall()
    portfolio = [dict(row) for row in rows]
    conn.close()
    return portfolio

def get_portfolio_out_of_sync(days=1):
    """Retrieves tickers whose cached analysis is older than the specified number of days."""
    expiry_date = datetime.now() - timedelta(days=days)
    expiry_str = expiry_date.strftime('%Y-%m-%d %H:%M:%S')

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT ticker FROM analysis_cache
        WHERE updated_at < ? AND updated_at IS NOT NULL
        ORDER BY updated_at ASC
    """, (expiry_str,))
    
    rows = cursor.fetchall()
    expired_tickers = [dict(row) for row in rows]
    conn.close()
    
    return expired_tickers

def add_ticker(ticker: str):
    """Adds a new stock ticker to the portfolio."""
    ticker = ticker.strip().upper()
    if not ticker:
        return False
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO portfolio (ticker) VALUES (?)", (ticker,))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        # Ticker already exists in portfolio
        success = False
    except Exception as e:
        print(f"Error adding ticker {ticker}: {e}")
        success = False
    finally:
        conn.close()
    return success

def remove_ticker(ticker: str):
    """Removes a stock ticker from the portfolio and deletes its cached data."""
    ticker = ticker.strip().upper()
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Enable foreign keys so cascading delete works if enabled, or delete manually
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("DELETE FROM portfolio WHERE ticker = ?", (ticker,))
        success = cursor.rowcount > 0
        
        # Also clean up caches explicitly in case cascade delete is not enabled in this SQLite environment
        cursor.execute("DELETE FROM analysis_cache WHERE ticker = ?", (ticker,))
        cursor.execute("DELETE FROM history_cache WHERE ticker = ?", (ticker,))
        conn.commit()
    except Exception as e:
        print(f"Error removing ticker {ticker}: {e}")
        success = False
    finally:
        conn.close()
    return success

def save_analysis(data: dict):
    """Saves or updates technical analysis results for a stock."""
    # Ensure new agent keys are present in dictionary to prevent SQLite binding errors
    db_data = data.copy()
    db_data.setdefault("agent_summary", None)
    db_data.setdefault("agent_bull_bear", None)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT OR REPLACE INTO analysis_cache (
                ticker, company_name, current_price, daily_change, daily_change_percent,
                volume, fifty_two_week_high, fifty_two_week_low, sma_20, sma_50, sma_signal,
                rsi_14, rsi_signal, macd, macd_signal, macd_hist, macd_signal_type,
                summary_signal, profit_margin, earnings_growth, revenue_growth,
                agent_summary, agent_bull_bear, updated_at
            ) VALUES (
                :ticker, :company_name, :current_price, :daily_change, :daily_change_percent,
                :volume, :fifty_two_week_high, :fifty_two_week_low, :sma_20, :sma_50, :sma_signal,
                :rsi_14, :rsi_signal, :macd, :macd_signal, :macd_hist, :macd_signal_type,
                :summary_signal, :profit_margin, :earnings_growth, :revenue_growth,
                :agent_summary, :agent_bull_bear, :updated_at
            )
        """, db_data)
        conn.commit()
        success = True
    except Exception as e:
        print(f"Error saving analysis for {db_data.get('ticker')}: {e}")
        success = False
    finally:
        conn.close()
    return success

def get_all_analyses():
    """Retrieves cached technical analysis details for all portfolio stocks."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.ticker, a.company_name, a.current_price, a.daily_change, a.daily_change_percent,
               a.volume, a.fifty_two_week_high, a.fifty_two_week_low, a.sma_20, a.sma_50, a.sma_signal,
               a.rsi_14, a.rsi_signal, a.macd, a.macd_signal, a.macd_hist, a.macd_signal_type,
               a.summary_signal, a.profit_margin, a.earnings_growth, a.revenue_growth,
               a.agent_summary, a.agent_bull_bear, a.updated_at
        FROM portfolio p
        LEFT JOIN analysis_cache a ON p.ticker = a.ticker
        ORDER BY p.ticker ASC
    """)
    rows = cursor.fetchall()
    analyses = [dict(row) for row in rows]
    conn.close()
    return analyses

def save_history(ticker: str, history_records: list[dict]):
    """Saves historical price and indicator data for charting."""
    ticker = ticker.upper()
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Delete old records to keep only recent history (e.g. last 180 days)
        # However, to be simple, we insert or replace new records, and then prune.
        for r in history_records:
            cursor.execute("""
                INSERT OR REPLACE INTO history_cache (ticker, date, close, sma_20, sma_50, rsi)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (ticker, r['date'], r['close'], r.get('sma_20'), r.get('sma_50'), r.get('rsi')))
        
        # Keep only the last 180 records in cache to avoid db bloating
        cursor.execute("""
            DELETE FROM history_cache 
            WHERE ticker = ? AND date NOT IN (
                SELECT date FROM history_cache 
                WHERE ticker = ? 
                ORDER BY date DESC 
                LIMIT 180
            )
        """, (ticker, ticker))
        
        conn.commit()
    except Exception as e:
        print(f"Error saving history for {ticker}: {e}")
    finally:
        conn.close()

def get_history(ticker: str):
    """Retrieves historical prices and indicator readings for charting."""
    ticker = ticker.upper()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT date, close, sma_20, sma_50, rsi
        FROM history_cache
        WHERE ticker = ?
        ORDER BY date ASC
    """, (ticker,))
    rows = cursor.fetchall()
    history = [dict(row) for row in rows]
    conn.close()
    return history

def get_ticker_analysis(ticker: str):
    """Retrieves cached technical analysis details for a single ticker."""
    ticker = ticker.strip().upper()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ticker, company_name, current_price, daily_change, daily_change_percent,
               volume, fifty_two_week_high, fifty_two_week_low, sma_20, sma_50, sma_signal,
               rsi_14, rsi_signal, macd, macd_signal, macd_hist, macd_signal_type,
               summary_signal, profit_margin, earnings_growth, revenue_growth,
               agent_summary, agent_bull_bear, updated_at
        FROM analysis_cache
        WHERE ticker = ?
    """, (ticker,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


# --- Research Reports DB Operations ---

def create_research_report(prompt: str) -> int:
    """Creates a new research report record with status 'PROCESSING' and returns its ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO research_reports (prompt, status)
        VALUES (?, 'PROCESSING')
    """, (prompt.strip(),))
    report_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return report_id

def update_research_report(report_id: int, status: str, content: str = None, error: str = None):
    """Updates status, content, error, and completed_at timestamp of a research report."""
    conn = get_db_connection()
    cursor = conn.cursor()
    completed_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if status in ['COMPLETED', 'FAILED'] else None
    cursor.execute("""
        UPDATE research_reports
        SET status = ?, content = ?, error = ?, completed_at = ?
        WHERE id = ?
    """, (status, content, error, completed_at, report_id))
    conn.commit()
    conn.close()

def get_all_research_reports() -> list[dict]:
    """Retrieves all research reports ordered by id DESC."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, prompt, status, content, error, created_at, completed_at
        FROM research_reports
        ORDER BY id DESC
    """)
    rows = cursor.fetchall()
    reports = [dict(row) for row in rows]
    conn.close()
    return reports

def get_research_report_by_id(report_id: int) -> dict:
    """Retrieves details of a single research report by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, prompt, status, content, error, created_at, completed_at
        FROM research_reports
        WHERE id = ?
    """, (report_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def delete_research_report(report_id: int) -> bool:
    """Deletes a research report from the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM research_reports WHERE id = ?", (report_id,))
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


