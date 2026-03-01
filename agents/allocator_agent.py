"""
Agente de Alocação de Ativos.
Suporta diferentes métodos: 'markowitz', 'risk_parity', 'equal'.
Todos os parâmetros são obtidos do config/settings.py, garantindo escalabilidade.
Os pesos retornados podem somar menos de 1 (o restante fica em cash).
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from scipy.optimize import minimize
from tools.database import get_prices
from config.settings import (
    MAX_POSITION_SIZE,
    TECHNICAL_DAYS_BACK,
    RISK_AVERSION,
    ALLOCATION_MAX_ITER,
    ALLOCATION_FTOL
)
import logging

logger = logging.getLogger(__name__)

class AllocatorAgent:
    def __init__(self,
                 method: str = "markowitz",
                 risk_aversion: Optional[float] = None,
                 max_weight: Optional[float] = None,
                 min_weight: float = 0.0,
                 max_iter: Optional[int] = None,
                 ftol: Optional[float] = None):
        """
        :param method: 'markowitz', 'risk_parity', 'equal'
        :param risk_aversion: se None, usa RISK_AVERSION do settings
        :param max_weight: se None, usa MAX_POSITION_SIZE do settings (limite por ativo)
        :param min_weight: peso mínimo (geralmente 0)
        :param max_iter: máximo de iterações para otimização (se None, usa ALLOCATION_MAX_ITER)
        :param ftol: tolerância para otimização (se None, usa ALLOCATION_FTOL)
        """
        self.method = method.lower()
        self.risk_aversion = risk_aversion if risk_aversion is not None else RISK_AVERSION
        self.max_weight = max_weight if max_weight is not None else MAX_POSITION_SIZE
        self.min_weight = min_weight
        self.max_iter = max_iter if max_iter is not None else ALLOCATION_MAX_ITER
        self.ftol = ftol if ftol is not None else ALLOCATION_FTOL

    def get_historical_prices(self, symbols: List[str], days: Optional[int] = None) -> pd.DataFrame:
        """Busca preços de fecho históricos alinhados e sem duplicatas."""
        if days is None:
            days = TECHNICAL_DAYS_BACK
        price_series = {}
        for sym in symbols:
            df = get_prices(sym)
            if df.empty:
                logger.warning(f"Sem dados históricos para {sym}")
                continue
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
            df.sort_index(inplace=True)
            df = df[~df.index.duplicated(keep='last')]
            df = df.iloc[-days:]
            price_series[sym] = df['close']

        if not price_series:
            return pd.DataFrame()

        prices_df = pd.DataFrame(price_series)
        prices_df.sort_index(inplace=True)
        prices_df.ffill(inplace=True)
        prices_df.dropna(inplace=True)
        return prices_df

    def calculate_returns(self, prices_df: pd.DataFrame) -> pd.DataFrame:
        return prices_df.pct_change().dropna()

    def calculate_expected_returns(self, signals: Dict[str, float], prices_df: pd.DataFrame) -> np.ndarray:
        """Combina sinais com médias históricas."""
        returns = self.calculate_returns(prices_df)
        mean_returns = returns.mean().values
        adjustment = np.array([signals.get(sym, 0.0) * 0.01 for sym in prices_df.columns])
        return mean_returns + adjustment

    def calculate_covariance(self, prices_df: pd.DataFrame) -> np.ndarray:
        returns = self.calculate_returns(prices_df)
        return returns.cov().values * 252

    def _markowitz_optimize(self, expected_returns: np.ndarray, cov_matrix: np.ndarray) -> Tuple[np.ndarray, str]:
        n = len(expected_returns)
        args = (expected_returns, cov_matrix, self.risk_aversion)

        def objective(weights, exp_ret, cov, risk_aversion):
            port_return = np.dot(weights, exp_ret)
            port_variance = np.dot(weights.T, np.dot(cov, weights))
            return -(port_return - 0.5 * risk_aversion * port_variance)

        constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
        bounds = [(self.min_weight, self.max_weight) for _ in range(n)]
        x0 = np.ones(n) / n

        try:
            result = minimize(objective, x0, args=args, method='SLSQP',
                              bounds=bounds, constraints=constraints,
                              options={'maxiter': self.max_iter, 'ftol': self.ftol})
            if result.success:
                return result.x, "Otimização Markowitz concluída."
            else:
                logger.warning(f"Markowitz falhou: {result.message}")
                # Fallback: alocar o máximo permitido para cada ativo (sem normalizar)
                weights = np.ones(n) * self.max_weight
                # Se a soma ultrapassar 1, normalizamos (embora com max_weight < 1/n, nunca ultrapassa)
                if np.sum(weights) > 1.0:
                    weights = weights / np.sum(weights)
                return weights, f"Falha: {result.message}. Usando pesos iguais ao limite máximo."
        except Exception as e:
            logger.error(f"Erro no Markowitz: {e}")
            weights = np.ones(n) * self.max_weight
            if np.sum(weights) > 1.0:
                weights = weights / np.sum(weights)
            return weights, f"Erro: {e}. Usando pesos iguais ao limite máximo."

    def _risk_parity_optimize(self, cov_matrix: np.ndarray) -> Tuple[np.ndarray, str]:
        """Risk Parity: pesos proporcionais ao inverso da volatilidade, respeitando limites."""
        volatilidades = np.sqrt(np.diag(cov_matrix))
        inv_vol = 1.0 / volatilidades
        weights = inv_vol / np.sum(inv_vol)
        # Aplicar limites
        weights = np.clip(weights, self.min_weight, self.max_weight)
        # Renormalizar para soma 1 (pode violar limites, mas é o melhor que podemos fazer)
        weights = weights / np.sum(weights)
        return weights, "Risk Parity baseado em volatilidade (simplificado)."

    def _equal_weights(self, n: int) -> Tuple[np.ndarray, str]:
        """Pesos iguais, respeitando o limite máximo. A soma pode ser menor que 1."""
        weights = np.ones(n) * self.max_weight
        if np.sum(weights) > 1.0:
            weights = weights / np.sum(weights)
        return weights, "Pesos iguais ajustados ao limite máximo (cash implícito)."

    def allocate(self, signals: Dict[str, float]) -> Tuple[Dict[str, float], str]:
        """
        Recebe dicionário de sinais (símbolo -> score combinado) e retorna
        pesos alvo e mensagem de justificação. Os pesos podem somar < 1 (cash).
        """
        symbols = list(signals.keys())
        if len(symbols) < 2:
            w = min(1.0, self.max_weight)
            return {symbols[0]: w}, f"Apenas um ativo, alocação limitada a {self.max_weight:.0%}."

        prices_df = self.get_historical_prices(symbols)
        if prices_df.empty or len(prices_df.columns) < len(symbols):
            missing = set(symbols) - set(prices_df.columns)
            logger.warning(f"Dados insuficientes para {missing}. Usando pesos iguais.")
            weights, reason = self._equal_weights(len(symbols))
            weight_dict = {symbols[i]: round(weights[i], 4) for i in range(len(symbols))}
            return weight_dict, reason

        if self.method == "markowitz":
            exp_ret = self.calculate_expected_returns(signals, prices_df)
            cov = self.calculate_covariance(prices_df)
            weights, reason = self._markowitz_optimize(exp_ret, cov)
        elif self.method == "risk_parity":
            cov = self.calculate_covariance(prices_df)
            weights, reason = self._risk_parity_optimize(cov)
        else:  # equal
            weights, reason = self._equal_weights(len(symbols))

        weight_dict = {symbols[i]: round(weights[i], 4) for i in range(len(symbols))}
        return weight_dict, reason

if __name__ == "__main__":
    alloc = AllocatorAgent()
    signals = {"AAPL": 0.6, "MSFT": -0.2, "GOOGL": 0.3}
    w, r = alloc.allocate(signals)
    print("Pesos:", w)
    print("Motivo:", r)
