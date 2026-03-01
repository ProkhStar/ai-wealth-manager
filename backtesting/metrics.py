"""
Funções para calcular métricas de performance a partir da curva de equity e trades.
"""
import pandas as pd
import numpy as np

def calculate_returns(equity_df: pd.DataFrame) -> pd.DataFrame:
    """Calcula retornos diários."""
    df = equity_df.sort_values('timestamp').copy()
    df['return'] = df['equity'].pct_change()
    return df

def total_return(equity_df: pd.DataFrame) -> float:
    """Retorno total no período."""
    if len(equity_df) < 2:
        return 0.0
    return (equity_df['equity'].iloc[-1] / equity_df['equity'].iloc[0]) - 1

def annualized_return(equity_df: pd.DataFrame, trading_days: int = 252) -> float:
    """Retorno anualizado."""
    ret = total_return(equity_df)
    days = (equity_df['timestamp'].iloc[-1] - equity_df['timestamp'].iloc[0]).days
    years = days / 365.25
    if years <= 0:
        return 0.0
    return (1 + ret) ** (1 / years) - 1

def sharpe_ratio(equity_df: pd.DataFrame, risk_free_rate: float = 0.02, trading_days: int = 252) -> float:
    """Índice de Sharpe."""
    returns = equity_df['equity'].pct_change().dropna()
    if len(returns) == 0:
        return 0.0
    excess_returns = returns - risk_free_rate / trading_days
    if excess_returns.std() == 0:
        return 0.0
    return np.sqrt(trading_days) * excess_returns.mean() / excess_returns.std()

def max_drawdown(equity_df: pd.DataFrame) -> float:
    """Máximo drawdown."""
    equity = equity_df['equity']
    peak = equity.expanding(min_periods=1).max()
    drawdown = (equity - peak) / peak
    return drawdown.min()

def calculate_metrics(equity_df: pd.DataFrame, trades_df: pd.DataFrame = None) -> dict:
    """Calcula e retorna dicionário com métricas."""
    if equity_df.empty:
        return {}
    metrics = {
        'total_return': total_return(equity_df),
        'annualized_return': annualized_return(equity_df),
        'sharpe': sharpe_ratio(equity_df),
        'max_drawdown': max_drawdown(equity_df),
    }
    if trades_df is not None and not trades_df.empty:
        metrics['num_trades'] = len(trades_df)
        # win_rate simplificado (precisa de pares compra/venda)
        # Por enquanto, apenas número de trades
    return metrics
