"""
Motor de backtesting para simular estratégias usando os agentes existentes.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

from agents.technical_agent import generate_signal as tech_signal
from agents.sentiment_agent import SentimentAgent
from agents.manager import ManagerAgent
from tools.database import get_prices
from config.settings import (
    MAX_POSITION_SIZE,
    STOP_LOSS_PCT,
    BACKTEST_COMMISSION,
    BACKTEST_SLIPPAGE,
    BACKTEST_POSITION_SIZE_PCT,
    BACKTEST_STOP_LOSS_PCT,
    BACKTEST_USE_SENTIMENT
)

logger = logging.getLogger(__name__)

class BacktestEngine:
    def __init__(self,
                 initial_capital: float = 10000.0,
                 commission: Optional[float] = None,
                 slippage: Optional[float] = None,
                 position_size_pct: Optional[float] = None,
                 stop_loss_pct: Optional[float] = None,
                 use_sentiment: Optional[bool] = None,
                 sentiment_agent: Optional[SentimentAgent] = None):
        """
        :param commission: comissão por trade (percentagem). Se None, usa BACKTEST_COMMISSION.
        :param slippage: slippage simulado. Se None, usa BACKTEST_SLIPPAGE.
        :param position_size_pct: percentagem do capital a alocar por trade. Se None, usa BACKTEST_POSITION_SIZE_PCT.
        :param stop_loss_pct: percentagem de stop loss. Se None, usa BACKTEST_STOP_LOSS_PCT.
        :param use_sentiment: se True, usa agente de sentimento. Se None, usa BACKTEST_USE_SENTIMENT.
        """
        self.initial_capital = initial_capital
        self.commission = commission if commission is not None else BACKTEST_COMMISSION
        self.slippage = slippage if slippage is not None else BACKTEST_SLIPPAGE
        self.position_size_pct = position_size_pct if position_size_pct is not None else BACKTEST_POSITION_SIZE_PCT
        self.stop_loss_pct = stop_loss_pct if stop_loss_pct is not None else BACKTEST_STOP_LOSS_PCT
        self.use_sentiment = use_sentiment if use_sentiment is not None else BACKTEST_USE_SENTIMENT
        self.sentiment_agent = sentiment_agent or (SentimentAgent() if self.use_sentiment else None)

        # Estado da simulação
        self.capital = initial_capital
        self.positions: Dict[str, Dict] = {}
        self.trades: List[Dict] = []
        self.equity_curve: List[tuple] = []

    def _get_decision(self, symbol: str, timestamp: pd.Timestamp, price: float) -> Dict:
        """Obtém a decisão do gestor para um dado momento (com dados até essa data)."""
        # Sinal técnico com data limite
        tech = tech_signal(symbol, end_date=timestamp)

        if self.use_sentiment and self.sentiment_agent:
            # Nota: o sentimento não tem suporte a data histórica; usamos o atual (não ideal)
            sent = self.sentiment_agent.analyze(symbol)
        else:
            sent = {'sentiment_score': 0.0, 'sentiment_label': 'NEUTRAL', 'confidence': 0.5}

        # Combinar usando o manager (instanciamos um novo para evitar interferência)
        manager = ManagerAgent()
        decision = manager.combine_signals(tech, sent, {}, price)  # fund_signal vazio
        return decision

    def run(self, symbol: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """
        Executa backtest para um símbolo num período (diário).
        Retorna DataFrame com curva de equity ou None se erro.
        """
        # Carregar dados históricos do símbolo
        df = get_prices(symbol)
        if df.empty:
            logger.error(f"Sem dados para {symbol}")
            return None

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        df.sort_index(inplace=True)

        # Filtrar período
        mask = (df.index >= start_date) & (df.index <= end_date)
        df = df.loc[mask]
        if df.empty:
            logger.error(f"Sem dados no período {start_date} a {end_date} para {symbol}")
            return None

        # Reiniciar estado
        self.capital = self.initial_capital
        self.positions = {}
        self.trades = []
        self.equity_curve = []

        for idx, row in df.iterrows():
            price = row['close']
            timestamp = idx

            # Verificar stop-loss para posições existentes
            for sym, pos in list(self.positions.items()):
                if price <= pos['stop_loss']:
                    qty = pos['qty']
                    self.capital += qty * price * (1 - self.commission - self.slippage)
                    self.trades.append({
                        'timestamp': timestamp,
                        'symbol': sym,
                        'side': 'SELL',
                        'qty': qty,
                        'price': price,
                        'reason': 'stop_loss'
                    })
                    del self.positions[sym]
                    logger.debug(f"Stop-loss acionado para {sym} a {price}")

            # Obter decisão
            decision = self._get_decision(symbol, timestamp, price)
            signal = decision['signal']
            confidence = decision['confidence']

            # Se não houver posição e sinal de compra
            if symbol not in self.positions and signal == 'BUY':
                # Calcular quantidade
                capital_to_use = self.capital * self.position_size_pct
                qty = capital_to_use / price
                if qty < 0.01:
                    continue
                # Executar compra
                cost = qty * price * (1 + self.commission + self.slippage)
                if cost <= self.capital:
                    self.capital -= cost
                    stop_price = price * (1 - self.stop_loss_pct)
                    self.positions[symbol] = {
                        'qty': qty,
                        'entry_price': price,
                        'stop_loss': stop_price
                    }
                    self.trades.append({
                        'timestamp': timestamp,
                        'symbol': symbol,
                        'side': 'BUY',
                        'qty': qty,
                        'price': price,
                        'reason': 'signal'
                    })
                    logger.debug(f"Compra {qty:.2f} {symbol} a {price:.2f}")

            # Se houver posição e sinal de venda
            elif symbol in self.positions and signal == 'SELL':
                qty = self.positions[symbol]['qty']
                self.capital += qty * price * (1 - self.commission - self.slippage)
                self.trades.append({
                    'timestamp': timestamp,
                    'symbol': symbol,
                    'side': 'SELL',
                    'qty': qty,
                    'price': price,
                    'reason': 'signal'
                })
                del self.positions[symbol]
                logger.debug(f"Venda {qty:.2f} {symbol} a {price:.2f}")

            # Calcular equity atual
            equity = self.capital
            for pos in self.positions.values():
                equity += pos['qty'] * price
            self.equity_curve.append((timestamp, equity))

        # Fechar posições remanescentes ao final
        if self.positions:
            last_price = df.iloc[-1]['close']
            for sym, pos in self.positions.items():
                qty = pos['qty']
                self.capital += qty * last_price * (1 - self.commission - self.slippage)
                self.trades.append({
                    'timestamp': df.index[-1],
                    'symbol': sym,
                    'side': 'SELL',
                    'qty': qty,
                    'price': last_price,
                    'reason': 'close_end'
                })
            self.positions = {}

        # Converter equity curve para DataFrame
        self.equity_df = pd.DataFrame(self.equity_curve, columns=['timestamp', 'equity'])
        return self.equity_df

    def get_trades_df(self) -> pd.DataFrame:
        """Retorna trades como DataFrame."""
        return pd.DataFrame(self.trades)
