import pandas as pd
import numpy as np
from typing import Dict, Optional
from tools.database import get_prices
import logging
from config.settings import (
    TECHNICAL_DAYS_BACK,
    RSI_PERIOD,
    MA_SHORT,
    MA_LONG,
    MIN_DATA_RECORDS,
    RSI_OVERSOLD,
    RSI_OVERBOUGHT,
    TECHNICAL_BASE_CONFIDENCE
)

logger = logging.getLogger(__name__)

def calculate_rsi(prices: pd.Series, period: int = RSI_PERIOD) -> pd.Series:
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def generate_signal(symbol: str, days_back: Optional[int] = None, end_date: Optional[pd.Timestamp] = None) -> Dict:
    """
    Gera sinal técnico.
    :param days_back: número de dias a considerar (se None, usa TECHNICAL_DAYS_BACK do settings)
    :param end_date: data final para filtrar os dados (evita lookahead em backtesting)
    """
    if days_back is None:
        days_back = TECHNICAL_DAYS_BACK

    df = get_prices(symbol)
    if df.empty:
        logger.warning(f"Sem dados para {symbol}")
        return {
            "symbol": symbol,
            "timestamp": None,
            "signal": "HOLD",
            "confidence": 0.0,
            "reason": "Sem dados",
            "indicators": {}
        }

    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df.set_index('timestamp', inplace=True)
    df.sort_index(inplace=True)

    if end_date:
        df = df[df.index <= end_date]

    if len(df) < MIN_DATA_RECORDS:
        logger.warning(f"Dados insuficientes para {symbol}. Necessário pelo menos {MIN_DATA_RECORDS} registos (tem {len(df)}).")
        return {
            "symbol": symbol,
            "timestamp": None,
            "signal": "HOLD",
            "confidence": 0.0,
            "reason": f"Dados insuficientes (apenas {len(df)} registos, necessário {MIN_DATA_RECORDS})",
            "indicators": {}
        }

    # Usar apenas os últimos days_back dias
    df = df.tail(days_back).copy()

    df["rsi"] = calculate_rsi(df["close"], period=RSI_PERIOD)
    df["ma_short"] = df["close"].rolling(window=MA_SHORT).mean()
    df["ma_long"] = df["close"].rolling(window=MA_LONG).mean()

    last_close = df["close"].iloc[-1]
    last_rsi = df["rsi"].iloc[-1]
    last_ma_short = df["ma_short"].iloc[-1]
    last_ma_long = df["ma_long"].iloc[-1]
    prev_ma_short = df["ma_short"].iloc[-2] if len(df) > 1 else last_ma_short
    prev_ma_long = df["ma_long"].iloc[-2] if len(df) > 1 else last_ma_long

    signal = "HOLD"
    confidence = TECHNICAL_BASE_CONFIDENCE
    reasons = []

    if last_rsi < RSI_OVERSOLD:
        signal = "BUY"
        confidence = 0.6
        reasons.append(f"RSI abaixo de {RSI_OVERSOLD} (sobrevendido)")
    elif last_rsi > RSI_OVERBOUGHT:
        signal = "SELL"
        confidence = 0.6
        reasons.append(f"RSI acima de {RSI_OVERBOUGHT} (sobrecomprado)")

    if last_ma_short > last_ma_long and prev_ma_short <= prev_ma_long:
        signal = "BUY"
        confidence = max(confidence, 0.7)
        reasons.append("Cruzamento de médias curta > longa (golden cross)")
    elif last_ma_short < last_ma_long and prev_ma_short >= prev_ma_long:
        signal = "SELL"
        confidence = max(confidence, 0.7)
        reasons.append("Cruzamento de médias curta < longa (death cross)")

    if last_close > last_ma_short and last_close > last_ma_long:
        if signal == "HOLD":
            signal = "BUY"
            confidence = 0.5
        reasons.append("Preço acima das médias curta e longa")
    elif last_close < last_ma_short and last_close < last_ma_long:
        if signal == "HOLD":
            signal = "SELL"
            confidence = 0.5
        reasons.append("Preço abaixo das médias curta e longa")

    reason_text = ". ".join(reasons) if reasons else "Sem sinais claros"

    return {
        "symbol": symbol,
        "timestamp": df.index[-1],
        "signal": signal,
        "confidence": round(confidence, 2),
        "reason": reason_text,
        "indicators": {
            "close": round(last_close, 2),
            "rsi": round(last_rsi, 2),
            "ma_short": round(last_ma_short, 2),
            "ma_long": round(last_ma_long, 2)
        }
    }

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    sinal = generate_signal("AAPL")
    print(sinal)
