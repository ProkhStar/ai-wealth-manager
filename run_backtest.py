"""
Exemplo de execução de backtest para AAPL.
"""
import logging
from backtesting.engine import BacktestEngine
from backtesting.metrics import calculate_metrics
from config.settings import (
    BACKTEST_COMMISSION,
    BACKTEST_SLIPPAGE,
    BACKTEST_POSITION_SIZE_PCT,
    BACKTEST_STOP_LOSS_PCT,
    BACKTEST_USE_SENTIMENT
)

logging.basicConfig(level=logging.INFO)

# Configurar o motor com valores do settings
engine = BacktestEngine(
    initial_capital=100000,
    commission=BACKTEST_COMMISSION,
    slippage=BACKTEST_SLIPPAGE,
    position_size_pct=BACKTEST_POSITION_SIZE_PCT,
    stop_loss_pct=BACKTEST_STOP_LOSS_PCT,
    use_sentiment=BACKTEST_USE_SENTIMENT
)

# Executar backtest para AAPL em janeiro de 2026
equity_df = engine.run('AAPL', '2026-01-01', '2026-02-28')

if equity_df is not None:
    trades_df = engine.get_trades_df()
    metrics = calculate_metrics(equity_df, trades_df)
    print("\n=== Métricas do Backtest ===")
    for k, v in metrics.items():
        print(f"{k}: {v:.4f}" if isinstance(v, float) else f"{k}: {v}")
    print(f"\nNúmero de trades: {len(trades_df)}")
    if not trades_df.empty:
        print("\nPrimeiros trades:")
        print(trades_df.head())
