"""
Ferramentas para otimização de carteiras.
Fornece funções para calcular fronteira eficiente, pesos ótimos (Markowitz, Risk Parity),
e métricas de risco/retorno.
"""
import numpy as np
import pandas as pd
from typing import Optional, Tuple, List
import logging
from config.settings import RISK_FREE_RATE, EFFICIENT_FRONTIER_POINTS

logger = logging.getLogger(__name__)

def calculate_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Calcula retornos logarítmicos diários a partir de preços de fecho."""
    return np.log(prices / prices.shift(1)).dropna()

def calculate_mean_variance(returns: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """Calcula retornos médios anuais e matriz de covariância anualizada."""
    mean_returns = returns.mean() * 252
    cov_matrix = returns.cov() * 252
    return mean_returns.values, cov_matrix.values

def optimal_weights_markowitz(returns: pd.DataFrame, risk_free_rate: float = RISK_FREE_RATE) -> np.ndarray:
    """
    Calcula os pesos ótimos pela abordagem de Markowitz (maximizar Índice de Sharpe).
    Resolve: max (w^T μ - r_f) / sqrt(w^T Σ w)
    """
    from scipy.optimize import minimize

    mean_returns, cov_matrix = calculate_mean_variance(returns)
    num_assets = len(mean_returns)

    # Função objetivo: negativo do Índice de Sharpe
    def neg_sharpe(weights):
        port_return = np.dot(weights, mean_returns)
        port_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
        sharpe = (port_return - risk_free_rate) / port_vol
        return -sharpe

    # Restrições: soma dos pesos = 1
    constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
    # Limites: pesos entre 0 e 1 (sem vendas a descoberto)
    bounds = tuple((0, 1) for _ in range(num_assets))

    # Ponto inicial: igualmente ponderado
    init_guess = np.ones(num_assets) / num_assets

    result = minimize(neg_sharpe, init_guess, method='SLSQP', bounds=bounds, constraints=constraints)

    if not result.success:
        logger.warning("Otimização Markowitz não convergiu. Retornando pesos iguais.")
        return init_guess

    return result.x

def optimal_weights_risk_parity(returns: pd.DataFrame) -> np.ndarray:
    """
    Calcula pesos pela abordagem Risk Parity (igual contribuição de risco).
    """
    from scipy.optimize import minimize

    _, cov_matrix = calculate_mean_variance(returns)
    num_assets = len(cov_matrix)

    def risk_contribution(weights, cov):
        port_vol = np.sqrt(np.dot(weights.T, np.dot(cov, weights)))
        # Contribuição marginal de cada ativo
        marginal = np.dot(cov, weights) / port_vol
        # Contribuição total de cada ativo (peso * marginal)
        rc = weights * marginal
        return rc

    def risk_parity_objective(weights, cov):
        rc = risk_contribution(weights, cov)
        # Queremos que todas as contribuições sejam iguais
        target = np.mean(rc)
        return np.sum((rc - target) ** 2)

    constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
    bounds = tuple((0, 1) for _ in range(num_assets))
    init_guess = np.ones(num_assets) / num_assets

    result = minimize(risk_parity_objective, init_guess, args=(cov_matrix,),
                      method='SLSQP', bounds=bounds, constraints=constraints)

    if not result.success:
        logger.warning("Otimização Risk Parity não convergiu. Retornando pesos iguais.")
        return init_guess

    return result.x

def efficient_frontier(returns: pd.DataFrame, num_points: int = EFFICIENT_FRONTIER_POINTS) -> Tuple[np.ndarray, np.ndarray, List[np.ndarray]]:
    """
    Calcula a fronteira eficiente (retorno vs volatilidade) para um conjunto de retornos.
    Retorna: array de volatilidades, array de retornos, lista de pesos correspondentes.
    """
    from scipy.optimize import minimize

    mean_returns, cov_matrix = calculate_mean_variance(returns)
    num_assets = len(mean_returns)

    # Função para minimizar volatilidade dado um retorno alvo
    def portfolio_volatility(weights):
        return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))

    # Restrições e limites
    constraints = [
        {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
        {'type': 'eq', 'fun': lambda x: np.dot(x, mean_returns) - target}
    ]
    bounds = tuple((0, 1) for _ in range(num_assets))

    # Encontrar mínimo e máximo retorno possível
    # Máximo: carteira 100% no ativo com maior retorno
    max_return = mean_returns.max()
    # Mínimo: carteira 100% no ativo com menor retorno
    min_return = mean_returns.min()

    target_returns = np.linspace(min_return, max_return, num_points)
    frontier_vol = []
    frontier_weights = []

    for target in target_returns:
        # Atualiza a restrição de retorno
        constraints[1]['fun'] = lambda x: np.dot(x, mean_returns) - target
        result = minimize(portfolio_volatility, np.ones(num_assets)/num_assets,
                          method='SLSQP', bounds=bounds, constraints=constraints)
        if result.success:
            frontier_vol.append(result.fun)
            frontier_weights.append(result.x)
        else:
            frontier_vol.append(np.nan)
            frontier_weights.append(np.nan)

    return np.array(target_returns), np.array(frontier_vol), frontier_weights

# Exemplo de uso rápido
if __name__ == "__main__":
    # Gerar dados sintéticos para teste
    dates = pd.date_range('2025-01-01', periods=500, freq='D')
    symbols = ['AAPL', 'MSFT', 'GOOGL']
    prices = pd.DataFrame(np.random.randn(500,3).cumsum(axis=0)+100, index=dates, columns=symbols)
    rets = calculate_returns(prices)
    print("Pesos Markowitz (Sharpe):", optimal_weights_markowitz(rets))
    print("Pesos Risk Parity:", optimal_weights_risk_parity(rets))
