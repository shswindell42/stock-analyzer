import pandas as pd
import numpy as np

def calculate_sma(series: pd.Series, period: int) -> pd.Series:
    """Calculates Simple Moving Average for a given period."""
    return series.rolling(window=period).mean()

def calculate_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """
    Calculates standard Relative Strength Index (Wilder's exponential smoothing).
    """
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    
    # Wilder's smoothing uses alpha = 1 / period, which corresponds to ewm com = period - 1
    avg_gain = gain.ewm(com=period - 1, adjust=False).mean()
    avg_loss = loss.ewm(com=period - 1, adjust=False).mean()
    
    # Calculate division safely
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    
    # Where avg_loss is 0 and avg_gain is 0, it is a flat trend (RSI = 50)
    # Where avg_loss is 0 and avg_gain > 0, it has purely gains (RSI = 100)
    rsi = np.where((avg_loss == 0) & (avg_gain > 0), 100.0, rsi)
    rsi = np.where((avg_loss == 0) & (avg_gain == 0), 50.0, rsi)
    
    return pd.Series(rsi, index=series.index).fillna(50)

def calculate_macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculates MACD Line, Signal Line, and MACD Histogram.
    """
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    macd_hist = macd_line - signal_line
    
    return macd_line, signal_line, macd_hist

def generate_signals(df: pd.DataFrame) -> dict:
    """
    Takes a DataFrame of daily historical prices (must include 'Close'),
    calculates technical indicators, and generates individual and summary recommendations.
    
    Returns a dictionary with the latest calculated values and signals.
    """
    if len(df) < 50:
        # We need at least 50 periods of data for SMA 50
        raise ValueError("Insufficient data history (need at least 50 close prices)")
        
    df = df.copy()
    
    # Compute Indicators
    df['SMA_20'] = calculate_sma(df['Close'], 20)
    df['SMA_50'] = calculate_sma(df['Close'], 50)
    df['RSI_14'] = calculate_rsi(df['Close'], 14)
    macd_line, signal_line, macd_hist = calculate_macd(df['Close'])
    df['MACD'] = macd_line
    df['MACD_Signal'] = signal_line
    df['MACD_Hist'] = macd_hist
    
    # Get the latest row for analysis
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else latest
    
    # 1. SMA Crossover Signal
    # Golden cross / Bullish trend = SMA 20 > SMA 50
    sma_20 = float(latest['SMA_20'])
    sma_50 = float(latest['SMA_50'])
    if pd.isna(sma_20) or pd.isna(sma_50):
        sma_signal = "NEUTRAL"
    elif sma_20 > sma_50:
        sma_signal = "BUY"
    else:
        sma_signal = "SELL"
        
    # 2. RSI Signal
    rsi = float(latest['RSI_14'])
    if pd.isna(rsi):
        rsi_signal = "NEUTRAL"
    elif rsi < 30:
        rsi_signal = "BUY"  # Oversold
    elif rsi > 70:
        rsi_signal = "SELL"  # Overbought
    else:
        rsi_signal = "NEUTRAL"
        
    # 3. MACD Crossover Signal
    macd = float(latest['MACD'])
    macd_sig = float(latest['MACD_Signal'])
    if pd.isna(macd) or pd.isna(macd_sig):
        macd_signal_type = "NEUTRAL"
    elif macd > macd_sig:
        macd_signal_type = "BUY"  # MACD above signal (Bullish)
    else:
        macd_signal_type = "SELL"  # MACD below signal (Bearish)
        
    # 4. Score Summary Signal
    # Compute score to derive summary signal:
    # SMA Buy/Sell gives +1 / -1
    # RSI Buy/Sell gives +1 / -1, Neutral = 0
    # MACD Buy/Sell gives +1 / -1
    score = 0
    
    # SMA weighting
    if sma_signal == "BUY":
        score += 1
    elif sma_signal == "SELL":
        score -= 1
        
    # RSI weighting
    if rsi_signal == "BUY":
        score += 1
    elif rsi_signal == "SELL":
        score -= 1
        
    # MACD weighting
    if macd_signal_type == "BUY":
        score += 1
    elif macd_signal_type == "SELL":
        score -= 1
        
    # Map score to summary recommendation
    if score >= 2:
        summary_signal = "STRONG BUY"
    elif score == 1:
        summary_signal = "BUY"
    elif score == 0:
        summary_signal = "HOLD"
    elif score == -1:
        summary_signal = "SELL"
    else:
        summary_signal = "STRONG SELL"
        
    return {
        "current_price": float(latest['Close']),
        "sma_20": None if pd.isna(sma_20) else sma_20,
        "sma_50": None if pd.isna(sma_50) else sma_50,
        "sma_signal": sma_signal,
        "rsi_14": None if pd.isna(rsi) else rsi,
        "rsi_signal": rsi_signal,
        "macd": None if pd.isna(macd) else macd,
        "macd_signal": None if pd.isna(macd_sig) else macd_sig,
        "macd_hist": None if pd.isna(latest['MACD_Hist']) else float(latest['MACD_Hist']),
        "macd_signal_type": macd_signal_type,
        "summary_signal": summary_signal,
        # Also return history dataframe for DB storage
        "history_df": df[['Close', 'SMA_20', 'SMA_50', 'RSI_14']]
    }
