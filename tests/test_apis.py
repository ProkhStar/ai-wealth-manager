import os
import logging
import pytest
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@pytest.mark.skipif(not os.getenv("ALPACA_API_KEY"), reason="ALPACA_API_KEY não configurada")
def test_alpaca_trading_connection():
    from alpaca.trading.client import TradingClient

    api_key = os.getenv("ALPACA_API_KEY")
    secret_key = os.getenv("ALPACA_SECRET_KEY")
    client = TradingClient(api_key, secret_key, paper=True)

    try:
        account = client.get_account()
        logger.info(f"Conta Alpaca: saldo = ")
        assert account is not None
        assert float(account.cash) > 0
    except Exception as e:
        logger.error(f"Falha na conexão Alpaca Trading: {e}")
        raise

@pytest.mark.skipif(not os.getenv("ALPACA_API_KEY"), reason="ALPACA_API_KEY não configurada")
def test_alpaca_market_data():
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockLatestQuoteRequest

    api_key = os.getenv("ALPACA_API_KEY")
    secret_key = os.getenv("ALPACA_SECRET_KEY")
    client = StockHistoricalDataClient(api_key, secret_key)

    try:
        request = StockLatestQuoteRequest(symbol_or_symbols=["AAPL"])
        quotes = client.get_stock_latest_quote(request)
        quote = quotes["AAPL"]
        logger.info(f"AAPL - Ask: {quote.ask_price}, Bid: {quote.bid_price}")
        assert quote.ask_price > 0
    except Exception as e:
        logger.error(f"Falha no market data Alpaca: {e}")
        raise

@pytest.mark.skipif(not os.getenv("ALPHA_VANTAGE_API_KEY"), reason="ALPHA_VANTAGE_API_KEY não configurada")
def test_alpha_vantage():
    import requests

    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    url = "https://www.alphavantage.co/query"
    params = {
        "function": "CURRENCY_EXCHANGE_RATE",
        "from_currency": "EUR",
        "to_currency": "USD",
        "apikey": api_key,
    }

    try:
        response = requests.get(url, params=params)
        data = response.json()
        rate = data["Realtime Currency Exchange Rate"]["5. Exchange Rate"]
        logger.info(f"EUR/USD: {rate}")
        assert float(rate) > 0
    except Exception as e:
        logger.error(f"Falha Alpha Vantage: {e}")
        raise

@pytest.mark.skipif(not os.getenv("TAVILY_API_KEY"), reason="TAVILY_API_KEY não configurada")
def test_tavily_search():
    from tavily import TavilyClient

    client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

    try:
        response = client.search(query="Apple stock news", search_depth="basic")
        logger.info(f"Resultados encontrados: {len(response['results'])}")
        assert len(response['results']) > 0
    except Exception as e:
        logger.error(f"Falha Tavily: {e}")
        raise

@pytest.mark.skipif(not os.getenv("GROQ_API_KEY"), reason="GROQ_API_KEY não configurada")
def test_groq_llm():
    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.7,
        api_key=os.getenv("GROQ_API_KEY")
    )

    try:
        messages = [HumanMessage(content="Responda apenas com a palavra 'OK'")]
        response = llm.invoke(messages)
        logger.info(f"Resposta Groq: {response.content.strip()}")
        assert "OK" in response.content
    except Exception as e:
        logger.error(f"Falha Groq: {e}")
        raise

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
