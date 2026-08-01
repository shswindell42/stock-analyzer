# QuantumTrade: Stock Portfolio & Technical Analyzer

QuantumTrade is a premium, self-contained stock portfolio analyzer. It tracking user-defined stock tickers, fetches historical market data and company profiles from Yahoo Finance (`yfinance`), computes key technical indicators and corporate fundamentals, caches them in a local SQLite database, and visualizes them on a glassmorphic dashboard.


## Presentation

This repo is for a demo of using Microsoft Foundry to host agents used by the app. The app connects to the agents to get insights and recommendations for stocks, and the agents use this information to generate reports. This is accomplished using the azure-ai-projects library as well as the Microsoft Agent Framework.

The presentation for this repo can be found here
https://docs.google.com/presentation/d/1UuSnX8XSEAGjximSVUB3uMrM4JuLQbOdREOWQOeHzyE/edit?usp=sharing


## Key Features

1. **Integrated Technical Modeler**: Calculates Simple Moving Average (SMA) trend crossovers, Relative Strength Index (RSI) momentum, and MACD divergence. Signals are aggregated into a single score-weighted recommendation badge (**STRONG BUY**, **BUY**, **HOLD**, **SELL**, **STRONG SELL**).
2. **Corporate Fundamentals**: Displays core balance sheet health metrics—**Profit Margin**, **Revenue Growth**, and **Earnings Growth**—with positive/negative color-coded alerts.
3. **SQLite Caching Layer**: Stores active portfolio configurations, historical timelines, and indicators. Features an automatic database schema migration that evolves tables via SQL `ALTER TABLE` operations on server boot.
4. **Async Thread Scheduler**: Runs an async background task that processes and caches stock statistics periodically. Uses semaphores and delays to avoid rate-limiting.
5. **Premium Glassmorphic SPA Frontend**: A fluid dashboard containing dynamic stock grid cards, responsive drawer layouts, visual indicators, narrative technical diagnostic texts, and dual-axis interactive price history and momentum charts powered by `Chart.js`.

---

## Directory Architecture

```
/home/spenc/stock-analyzer/
├── pyproject.toml             # Python project definition and dependencies
├── main.py                    # Application entrypoint & Static files mounter
├── test_backend.py            # Backend automated test suite
├── stock_analyzer.db          # Active SQLite database cache (auto-created)
└── app/
    ├── __init__.py
    ├── database.py            # SQLite schema configuration & query interfaces
    ├── indicators.py          # Mathematical formulas (SMA, RSI, MACD, aggregate scores)
    ├── scheduler.py           # Periodic scraping background loop using thread pools
    ├── api.py                 # REST API endpoints (GET, POST, DELETE actions)
    └── static/                # Single Page Application Assets
        ├── index.html         # Elegant grid dashboard markup
        ├── css/
        │   └── styles.css     # Premium glassmorphic stylesheet
        └── js/
        │   └── app.js         # Reactive UI controllers, API integrations, & Chart.js
```

---

## Installation & Setup

Ensure you have **Python 3.12+** and **uv** installed.

### 1. Initialize Virtual Environment & Install Dependencies
First, initialize the virtual environment (if not already done):
```bash
uv venv
```

Next, sync/install the package dependencies:
```bash
uv pip install fastapi "uvicorn[standard]" yfinance pandas numpy
```

---

## Running the Application

### 1. Launch the Server
Execute the entrypoint script to launch the FastAPI backend server:
```bash
.venv/bin/python main.py
```

Uvicorn will start listening on the default local address:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
Starting stock portfolio analyzer backend...
SQLite database initialized successfully.
Background scheduler started successfully.
INFO:     Application startup complete.
```

### 2. Access the Dashboard
Open your web browser and navigate to:
[**http://127.0.0.1:8000**](http://127.0.0.1:8000)

* Use the floating text input in the sidebar to search and track new tickers.
* Suggestions like `AAPL`, `TSLA`, `NVDA` can be clicked to quickly add them.
* Click **Refresh Portfolio** to force an immediate recalculation of all signals.
* Click on individual stock cards to slide out the detailed technical charting drawer.
* Hover over cards to reveal the red **Delete Trash** icon to remove them.

---

## Running Automated Tests

To verify database query pipelines, mathematical models, and edge cases, execute the unittest suite:
```bash
.venv/bin/python -m unittest test_backend.py
```

Expected output:
```
Ran 4 tests in 0.048s

OK
```

---

## Detailed Code Walkthrough

### 1. SQLite DB Schema & Migrations (`app/database.py`)
Configures the SQLite connection. The `init_db()` routine generates three database tables: `portfolio`, `analysis_cache`, and `history_cache`.
* **Automatic Migrations**: When updating database structures (like adding `profit_margin`), `init_db` uses SQLite PRAGMAs to inspect the active columns and automatically alters the tables.

### 2. Math Calculations (`app/indicators.py`)
Computes indicators:
* **SMA**: A simple 20-day and 50-day rolling mean crossover.
* **Wilder's RSI**: A smoothed relative strength index over a rolling 14-day gain/loss ratio. Handles division by zero for flat trends.
* **MACD**: Measures difference between 12-day and 26-day EMAs plotted against a 9-day Signal EMA.
* **Weight Scoring**: Sums indicators (Buy adds $+1$, Sell subtracts $-1$, Neutral is $0$) to compile summary badges.

### 3. Background Job Scheduler (`app/scheduler.py`)
Runs an `asyncio` task loop. Because `yfinance` utilizes synchronous networking, tasks are delegated to separate threads via `asyncio.to_thread` to maintain responsive API endpoints. A semaphore limits concurrent calls to avoid rate-limiting issues.

### 4. REST API Routing (`app/api.py`)
Exposes REST endpoints that link the frontend client to SQLite queries and task controls:
* `GET /api/portfolio`: Delivers latest cached stocks and indicators.
* `POST /api/portfolio`: Adds symbol and launches a single-ticker update job.
* `DELETE /api/portfolio/{ticker}`: Removes ticker and clears caches.
* `POST /api/portfolio/refresh`: Instantly triggers background recalculations.
* `GET /api/portfolio/{ticker}/history`: Serializes 180-day price/indicator arrays.

### 5. Client Application (`app/static/`)
* **`index.html`**: Markup specifying the grid widgets, cards, and side drawing details panel.
* **`styles.css`**: Vanila CSS layout rules containing glassmorphic gradients, scale hover lifts, positive/negative glowing borders, and animations.
* **`js/app.js`**: Client-side JavaScript that pulls API records, manages reactive rendering, triggers toast notifications, and renders charts using `Chart.js`.
