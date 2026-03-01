import os
from dotenv import load_dotenv

load_dotenv()

ENV = os.getenv("ENV", "development")

# Bases de dados
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/market_data.db")

# Vector DB
VECTOR_DB_PROVIDER = os.getenv("VECTOR_DB_PROVIDER", "chroma")
CHROMA_PATH = os.getenv("CHROMA_PATH", "./data/chroma")

# APIs de mercado
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY", "")
BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
BINANCE_SECRET = os.getenv("BINANCE_SECRET_KEY", "")

# Alpaca
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
ALPACA_DATA_URL = os.getenv("ALPACA_DATA_URL", "https://data.alpaca.markets")

# Tavily
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")

# Groq
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Limites de risco
MAX_POSITION_SIZE = float(os.getenv("MAX_POSITION_SIZE", "0.50"))
STOP_LOSS_PCT = float(os.getenv("STOP_LOSS_PCT", "0.10"))
SLIPPAGE_PCT = float(os.getenv("SLIPPAGE_PCT", "0.001"))
TRANSACTION_COSTS = float(os.getenv("TRANSACTION_COSTS", "0.0005"))

# Configurações dos agentes
TECHNICAL_DAYS_BACK = int(os.getenv("TECHNICAL_DAYS_BACK", "60"))

# Pesos dos agentes (valores entre 0 e 1; não precisam somar 1)
TECH_WEIGHT = float(os.getenv("TECH_WEIGHT", "0.4"))
SENT_WEIGHT = float(os.getenv("SENT_WEIGHT", "0.3"))
FUND_WEIGHT = float(os.getenv("FUND_WEIGHT", "0.3"))

# Parâmetros de otimização de carteira
RISK_AVERSION = float(os.getenv("RISK_AVERSION", "1.0"))
ALLOCATION_MAX_ITER = int(os.getenv("ALLOCATION_MAX_ITER", "1000"))
ALLOCATION_FTOL = float(os.getenv("ALLOCATION_FTOL", "1e-9"))

# Parâmetros dos agentes (fundamental, manager, risk, sentiment, technical)
FUNDAMENTAL_BUY_THRESHOLD = float(os.getenv("FUNDAMENTAL_BUY_THRESHOLD", "0.6"))
FUNDAMENTAL_SELL_THRESHOLD = float(os.getenv("FUNDAMENTAL_SELL_THRESHOLD", "0.4"))
FUNDAMENTAL_HOLD_CONFIDENCE = float(os.getenv("FUNDAMENTAL_HOLD_CONFIDENCE", "0.5"))

MANAGER_BUY_THRESHOLD = float(os.getenv("MANAGER_BUY_THRESHOLD", "0.3"))
MANAGER_SELL_THRESHOLD = float(os.getenv("MANAGER_SELL_THRESHOLD", "-0.3"))
SENTIMENT_DEFAULT_CONFIDENCE = float(os.getenv("SENTIMENT_DEFAULT_CONFIDENCE", "0.5"))
FUNDAMENTAL_DEFAULT_CONFIDENCE = float(os.getenv("FUNDAMENTAL_DEFAULT_CONFIDENCE", "0.5"))

TAKE_PROFIT_PCT = float(os.getenv("TAKE_PROFIT_PCT", "0.1"))
TRAILING_STOP_PCT = float(os.getenv("TRAILING_STOP_PCT", "0.05"))

SENTIMENT_MODEL = os.getenv("SENTIMENT_MODEL", "llama-3.3-70b-versatile")
SENTIMENT_TEMPERATURE = float(os.getenv("SENTIMENT_TEMPERATURE", "0.3"))
SENTIMENT_MAX_RESULTS = int(os.getenv("SENTIMENT_MAX_RESULTS", "5"))
SENTIMENT_FALLBACK_THRESHOLD = float(os.getenv("SENTIMENT_FALLBACK_THRESHOLD", "0.2"))

RSI_PERIOD = int(os.getenv("RSI_PERIOD", "14"))
MA_SHORT = int(os.getenv("MA_SHORT", "20"))
MA_LONG = int(os.getenv("MA_LONG", "50"))
MIN_DATA_RECORDS = int(os.getenv("MIN_DATA_RECORDS", "50"))
RSI_OVERSOLD = int(os.getenv("RSI_OVERSOLD", "30"))
RSI_OVERBOUGHT = int(os.getenv("RSI_OVERBOUGHT", "70"))
TECHNICAL_BASE_CONFIDENCE = float(os.getenv("TECHNICAL_BASE_CONFIDENCE", "0.3"))

# =========================================================================
# NOVAS VARIÁVEIS DA PASTA tools
# =========================================================================

# data_manager
DATA_UPDATE_INTERVAL_SECONDS = int(os.getenv("DATA_UPDATE_INTERVAL_SECONDS", "3600"))  # 1 hora
DATA_UPDATE_DAYS_BACK = int(os.getenv("DATA_UPDATE_DAYS_BACK", "100"))  # dias para atualizar dados

# market_data
DATA_SOURCE_PRIORITY = os.getenv("DATA_SOURCE_PRIORITY", "alphavantage,yahoo")  # ordem separada por vírgulas
ALPHA_VANTAGE_DAYS = int(os.getenv("ALPHA_VANTAGE_DAYS", "100"))

# portfolio_optimizer
RISK_FREE_RATE = float(os.getenv("RISK_FREE_RATE", "0.02"))
EFFICIENT_FRONTIER_POINTS = int(os.getenv("EFFICIENT_FRONTIER_POINTS", "50"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# =========================================================================
# Backtesting
# =========================================================================
BACKTEST_COMMISSION = float(os.getenv("BACKTEST_COMMISSION", "0.001"))
BACKTEST_SLIPPAGE = float(os.getenv("BACKTEST_SLIPPAGE", "0.001"))
BACKTEST_POSITION_SIZE_PCT = float(os.getenv("BACKTEST_POSITION_SIZE_PCT", str(MAX_POSITION_SIZE)))
BACKTEST_STOP_LOSS_PCT = float(os.getenv("BACKTEST_STOP_LOSS_PCT", str(STOP_LOSS_PCT)))
BACKTEST_USE_SENTIMENT = os.getenv("BACKTEST_USE_SENTIMENT", "False").lower() == "true"

# =========================================================================
# Backtesting
# =========================================================================
BACKTEST_COMMISSION = float(os.getenv("BACKTEST_COMMISSION", "0.001"))
BACKTEST_SLIPPAGE = float(os.getenv("BACKTEST_SLIPPAGE", "0.001"))
BACKTEST_POSITION_SIZE_PCT = float(os.getenv("BACKTEST_POSITION_SIZE_PCT", str(MAX_POSITION_SIZE)))
BACKTEST_STOP_LOSS_PCT = float(os.getenv("BACKTEST_STOP_LOSS_PCT", str(STOP_LOSS_PCT)))
BACKTEST_USE_SENTIMENT = os.getenv("BACKTEST_USE_SENTIMENT", "False").lower() == "true"
