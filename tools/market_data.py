import os
import logging
import pandas as pd
from datetime import datetime, timedelta
from typing import List
from dotenv import load_dotenv
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
import yfinance as yf
import requests

from tools.database import insert_price, get_prices
from config.settings import DATA_SOURCE_PRIORITY, ALPHA_VANTAGE_DAYS, DATA_UPDATE_DAYS_BACK

load_dotenv()
logger = logging.getLogger(__name__)

alpaca_client = None
if os.getenv("ALPACA_API_KEY") and os.getenv("ALPACA_SECRET_KEY"):
    alpaca_client = StockHistoricalDataClient(
        api_key=os.getenv("ALPACA_API_KEY"),
        secret_key=os.getenv("ALPACA_SECRET_KEY")
    )

def fetch_from_alpaca(symbol: str, start: datetime, end: datetime) -> pd.DataFrame:
    if not alpaca_client:
        logger.warning("Alpaca client nao configurado.")
        return pd.DataFrame()
    try:
        request = StockBarsRequest(
            symbol_or_symbols=[symbol],
            timeframe=TimeFrame.Day,
            start=start,
            end=end
        )
        bars = alpaca_client.get_stock_bars(request)
        if symbol in bars.data:
            df = bars.df.loc[[symbol]]
            df.reset_index(inplace=True)
            df.rename(columns={
                'timestamp': 'timestamp',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            }, inplace=True)
            return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"Erro Alpaca: {e}")
        return pd.DataFrame()

def fetch_from_yahoo(symbol: str, start: datetime, end: datetime) -> pd.DataFrame:
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start, end=end)
        if df.empty:
            return pd.DataFrame()
        df.reset_index(inplace=True)
        df['timestamp'] = pd.to_datetime(df['Date'])
        df.rename(columns={
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume'
        }, inplace=True)
        return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
    except Exception as e:
        logger.error(f"Erro Yahoo: {e}")
        return pd.DataFrame()

def fetch_from_alpha_vantage(symbol: str, days: int = ALPHA_VANTAGE_DAYS) -> pd.DataFrame:
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        logger.warning("Alpha Vantage API key nao configurada.")
        return pd.DataFrame()
    try:
        url = "https://www.alphavantage.co/query"
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "apikey": api_key,
            "outputsize": "compact"
        }
        response = requests.get(url, params=params)
        data = response.json()
        if "Time Series (Daily)" not in data:
            logger.error(f"Resposta inesperada Alpha Vantage: {data}")
            return pd.DataFrame()
        ts = data["Time Series (Daily)"]
        records = []
        for date, values in ts.items():
            records.append({
                "timestamp": pd.to_datetime(date),
                "open": float(values["1. open"]),
                "high": float(values["2. high"]),
                "low": float(values["3. low"]),
                "close": float(values["4. close"]),
                "volume": int(values["5. volume"])
            })
        df = pd.DataFrame(records)
        df.sort_values("timestamp", inplace=True)
        return df
    except Exception as e:
        logger.error(f"Erro Alpha Vantage: {e}")
        return pd.DataFrame()

def update_market_data(symbol: str, days_back: int = DATA_UPDATE_DAYS_BACK, source_priority: List[str] = None):
    if source_priority is None:
        # Converter string do settings em lista
        source_priority = [s.strip() for s in DATA_SOURCE_PRIORITY.split(",")]

    end = datetime.now()
    start = end - timedelta(days=days_back)

    existing = get_prices(symbol, start_date=start)
    if not existing.empty:
        last_date = existing['timestamp'].max()
        if last_date.date() >= end.date() - timedelta(days=1):
            logger.info(f"Dados de {symbol} ja atualizados ate {last_date}.")
            return

    df = pd.DataFrame()
    source_used = None
    for source in source_priority:
        logger.info(f"Tentando fonte: {source}")
        if source == "alpaca":
            df = fetch_from_alpaca(symbol, start, end)
        elif source == "yahoo":
            df = fetch_from_yahoo(symbol, start, end)
        elif source == "alphavantage":
            df = fetch_from_alpha_vantage(symbol, days=days_back)

        if not df.empty:
            logger.info(f"Obtidos {len(df)} registos de {source}")
            source_used = source
            break

    if df.empty:
        logger.error(f"Nao foi possivel obter dados para {symbol}.")
        return

    for _, row in df.iterrows():
        insert_price(
            symbol=symbol,
            timestamp=row['timestamp'],
            open=row['open'],
            high=row['high'],
            low=row['low'],
            close=row['close'],
            volume=row['volume'],
            source=source_used
        )
    logger.info(f"Dados de {symbol} atualizados com sucesso.")
