import unittest
import pandas as pd
import numpy as np
import os
import sqlite3
from datetime import datetime

# Import backend modules
from app.database import (
    init_db, 
    add_ticker, 
    remove_ticker, 
    get_portfolio, 
    get_all_analyses,
    DB_PATH
)
from app.indicators import calculate_sma, calculate_rsi, calculate_macd, generate_signals

class TestStockAnalyzer(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Use a separate test database to avoid messing with active app data
        cls.orig_db_path = DB_PATH
        import app.database
        app.database.DB_PATH = "test_stock_analyzer.db"
        init_db()

    @classmethod
    def tearDownClass(cls):
        # Remove test database file
        import app.database
        app.database.DB_PATH = cls.orig_db_path
        if os.path.exists("test_stock_analyzer.db"):
            os.remove("test_stock_analyzer.db")

    def setUp(self):
        # Clear tables before each test
        conn = sqlite3.connect("test_stock_analyzer.db")
        cursor = conn.cursor()
        cursor.execute("DELETE FROM portfolio")
        cursor.execute("DELETE FROM analysis_cache")
        cursor.execute("DELETE FROM history_cache")
        conn.commit()
        conn.close()

    def test_database_portfolio_operations(self):
        # 1. Test empty portfolio
        portfolio = get_portfolio()
        self.assertEqual(len(portfolio), 0)
        
        # 2. Add tickers
        success = add_ticker("AAPL")
        self.assertTrue(success)
        
        success = add_ticker("TSLA")
        self.assertTrue(success)
        
        # Adding duplicate should not insert again but handle gracefully
        success = add_ticker("AAPL")
        self.assertFalse(success)
        
        # Check portfolio length
        portfolio = get_portfolio()
        self.assertEqual(len(portfolio), 2)
        tickers = [item['ticker'] for item in portfolio]
        self.assertIn("AAPL", tickers)
        self.assertIn("TSLA", tickers)
        
        # 3. Delete ticker
        success = remove_ticker("TSLA")
        self.assertTrue(success)
        
        portfolio = get_portfolio()
        self.assertEqual(len(portfolio), 1)
        self.assertEqual(portfolio[0]['ticker'], "AAPL")

    def test_database_analysis_cache(self):
        # Add ticker first
        add_ticker("GOOG")
        
        # Build payload with fundamentals
        payload = {
            "ticker": "GOOG",
            "company_name": "Alphabet Inc.",
            "current_price": 175.50,
            "daily_change": 2.50,
            "daily_change_percent": 1.45,
            "volume": 25000000,
            "fifty_two_week_high": 180.00,
            "fifty_two_week_low": 130.00,
            "sma_20": 172.00,
            "sma_50": 168.00,
            "sma_signal": "BUY",
            "rsi_14": 58.50,
            "rsi_signal": "NEUTRAL",
            "macd": 1.20,
            "macd_signal": 0.85,
            "macd_hist": 0.35,
            "macd_signal_type": "BUY",
            "summary_signal": "STRONG BUY",
            "profit_margin": 0.2575,
            "earnings_growth": 0.1850,
            "revenue_growth": 0.1420,
            "agent_summary": "Strong indicators summary",
            "agent_bull_bear": "### Bull Case\n* Point\n\n### Bear Case\n* Point",
            "updated_at": datetime.now().isoformat()
        }
        
        # Save analysis
        from app.database import save_analysis
        success = save_analysis(payload)
        self.assertTrue(success)
        
        # Retrieve analysis details
        analyses = get_all_analyses()
        self.assertEqual(len(analyses), 1)
        
        goog_data = analyses[0]
        self.assertEqual(goog_data["ticker"], "GOOG")
        self.assertEqual(goog_data["company_name"], "Alphabet Inc.")
        self.assertAlmostEqual(goog_data["profit_margin"], 0.2575)
        self.assertAlmostEqual(goog_data["earnings_growth"], 0.1850)
        self.assertAlmostEqual(goog_data["revenue_growth"], 0.1420)
        self.assertEqual(goog_data["agent_summary"], "Strong indicators summary")
        self.assertEqual(goog_data["agent_bull_bear"], "### Bull Case\n* Point\n\n### Bear Case\n* Point")
        
        # 4. Test retrieving single ticker analysis
        from app.database import get_ticker_analysis
        goog_cache = get_ticker_analysis("GOOG")
        self.assertIsNotNone(goog_cache)
        self.assertEqual(goog_cache["ticker"], "GOOG")
        self.assertEqual(goog_cache["company_name"], "Alphabet Inc.")
        self.assertEqual(goog_cache["agent_summary"], "Strong indicators summary")
        
        # Test non-existent ticker query
        self.assertIsNone(get_ticker_analysis("XYZ"))

    def test_indicator_calculations(self):
        # Create a series of dummy prices (100 days ascending linearly)
        dates = pd.date_range(start="2026-01-01", periods=100)
        prices = [100.0 + i for i in range(100)]  # Clear strong upward trend
        df = pd.DataFrame({"Close": prices, "Volume": [1000] * 100}, index=dates)
        
        # 1. Test SMA calculations
        sma20 = calculate_sma(df['Close'], 20)
        self.assertEqual(len(sma20), 100)
        # The 20th element (index 19) should be the average of first 20 prices
        self.assertAlmostEqual(sma20.iloc[19], np.mean(prices[:20]))
        self.assertTrue(pd.isna(sma20.iloc[18]))  # 19th element should be nan
        
        # 2. Test RSI calculations (always upward, RSI should be high/neutral)
        rsi = calculate_rsi(df['Close'], 14)
        self.assertEqual(len(rsi), 100)
        # Upward trend RSI should be highly bullish/overbought (> 70 or close to 100)
        self.assertGreater(rsi.iloc[-1], 70)
        
        # 3. Test MACD calculations
        macd_line, signal_line, macd_hist = calculate_macd(df['Close'])
        self.assertEqual(len(macd_line), 100)
        self.assertEqual(len(signal_line), 100)
        self.assertEqual(len(macd_hist), 100)
        # Upward price acceleration means MACD line should be positive and above signal
        self.assertGreater(macd_line.iloc[-1], 0)
        
    def test_signal_generation(self):
        # Create a mock series of prices with a clear bullish crossover
        # Downward then strong upward spike to trigger crosses
        prices = [150.0 - i for i in range(25)] + [125.0 + i * 2 for i in range(25)]
        df = pd.DataFrame({"Close": prices, "Volume": [5000] * 50})
        
        # Process signals
        signals = generate_signals(df)
        
        # Verify result contains all required payload elements
        self.assertIn("current_price", signals)
        self.assertIn("sma_20", signals)
        self.assertIn("sma_50", signals)
        self.assertIn("sma_signal", signals)
        self.assertIn("rsi_14", signals)
        self.assertIn("rsi_signal", signals)
        self.assertIn("macd", signals)
        self.assertIn("macd_signal", signals)
        self.assertIn("macd_hist", signals)
        self.assertIn("macd_signal_type", signals)
        self.assertIn("summary_signal", signals)
        self.assertIn("history_df", signals)
        
        # Verify datatypes
        self.assertIsInstance(signals["current_price"], float)
        self.assertIsInstance(signals["summary_signal"], str)
        self.assertIn(signals["summary_signal"], ["STRONG BUY", "BUY", "HOLD", "SELL", "STRONG SELL"])

    def test_research_reports_db_and_workflow(self):
        from app.database import (
            create_research_report,
            get_research_report_by_id,
            get_all_research_reports,
            delete_research_report
        )
        from app.research_workflow import run_research_workflow
        
        # 1. Create a research report entry in DB
        prompt = "Research semiconductor stock trends and memory chip demand"
        report_id = create_research_report(prompt)
        self.assertIsNotNone(report_id)
        
        # 2. Check initial report details
        report = get_research_report_by_id(report_id)
        self.assertIsNotNone(report)
        self.assertEqual(report["prompt"], prompt)
        self.assertEqual(report["status"], "PROCESSING")
        
        # 3. Execute background research workflow
        run_research_workflow(report_id, prompt)
        
        # 4. Verify report has completed and contains content
        updated_report = get_research_report_by_id(report_id)
        self.assertEqual(updated_report["status"], "COMPLETED")
        self.assertIsNotNone(updated_report["content"])
        self.assertIn("Semiconductor", updated_report["content"])
        
        # 5. List all reports
        all_reports = get_all_research_reports()
        self.assertEqual(len(all_reports), 1)
        self.assertEqual(all_reports[0]["id"], report_id)
        
        # 6. Delete report
        success = delete_research_report(report_id)
        self.assertTrue(success)
        self.assertEqual(len(get_all_research_reports()), 0)

if __name__ == "__main__":
    unittest.main()

