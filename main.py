"""
Orquestrador principal com gestão de carteira multi-ativo.
Obtém sinais para todos os símbolos, calcula alocação alvo e executa ordens para rebalancear.
"""
import time
import logging
from typing import Dict, Optional
import pandas as pd

from agents.manager import ManagerAgent
from agents.allocator_agent import AllocatorAgent
from agents.risk_agent import RiskAgent
from tools.broker_api import AlpacaBroker
from tools.data_manager import ensure_data
from tools.database import init_database
from alpaca.trading.enums import OrderSide, OrderType
from config.settings import MAX_POSITION_SIZE, STOP_LOSS_PCT, TAKE_PROFIT_PCT
from config.symbols import SYMBOLS, COMPANY_NAMES

# Inicializa base de dados
init_database()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PortfolioOrchestrator:
    def __init__(self,
                 symbols=None,
                 companies=None,
                 confidence_threshold: float = 0.3,
                 allocation_method: str = "markowitz",
                 rebalance_threshold: float = 0.05):  # rebalanceia se desvio >5%
        self.symbols = symbols if symbols is not None else SYMBOLS
        self.companies = companies if companies is not None else COMPANY_NAMES
        self.confidence_threshold = confidence_threshold
        self.rebalance_threshold = rebalance_threshold

        self.broker = AlpacaBroker(paper=True)
        self.manager = ManagerAgent()  # gestor para cada ativo (usaremos analyze)
        self.allocator = AllocatorAgent(method=allocation_method)
        self.risk_agent = RiskAgent(self.broker)

    def get_current_prices(self) -> Dict[str, Optional[float]]:
        """Obtém preços atuais para todos os símbolos."""
        from alpaca.data.historical import StockHistoricalDataClient
        from alpaca.data.requests import StockLatestQuoteRequest
        client = StockHistoricalDataClient(
            api_key=self.broker.api_key,
            secret_key=self.broker.secret_key
        )
        prices = {}
        for symbol in self.symbols:
            try:
                request = StockLatestQuoteRequest(symbol_or_symbols=[symbol])
                quotes = client.get_stock_latest_quote(request)
                prices[symbol] = quotes[symbol].ask_price
            except Exception as e:
                logger.error(f"Erro ao obter preço de {symbol}: {e}")
                prices[symbol] = None
        return prices

    def get_current_positions(self) -> pd.Series:
        """Retorna as quantidades atuais para cada símbolo (índice = símbolo, valor = quantidade)."""
        positions = self.broker.get_positions()
        pos_dict = {p.symbol: float(p.qty) for p in positions}
        # Garantir que todos os símbolos aparecem (com 0)
        return pd.Series({sym: pos_dict.get(sym, 0.0) for sym in self.symbols})

    def get_portfolio_value(self, prices: Dict[str, float], positions: pd.Series) -> float:
        """Calcula o valor total da carteira (cash + posições)."""
        account = self.broker.get_account()
        cash = float(account.cash)
        positions_value = sum(positions[sym] * prices[sym] for sym in self.symbols if prices[sym] is not None)
        return cash + positions_value

    def collect_signals(self, prices: Dict[str, float]) -> Dict[str, Dict]:
        """Obtém sinais do manager para cada símbolo (com dados garantidos)."""
        signals = {}
        for symbol in self.symbols:
            if not ensure_data(symbol, min_records=50):
                logger.warning(f"Dados insuficientes para {symbol}, ignorando sinal.")
                continue
            company = self.companies.get(symbol, symbol)
            price = prices.get(symbol)
            if price is None:
                continue
            decision = self.manager.analyze(symbol, company, price)
            # Só considerar se confiança > threshold
            if decision['confidence'] >= self.confidence_threshold:
                signals[symbol] = decision
            else:
                logger.info(f"Sinal de {symbol} com baixa confiança ({decision['confidence']}), ignorado.")
        return signals

    def calculate_target_weights(self, signals: Dict[str, Dict]) -> pd.Series:
        """Calcula pesos alvo usando o alocador."""
        if not signals:
            logger.warning("Sem sinais válidos. Manter posições atuais.")
            return pd.Series(index=self.symbols, data=0.0)
        # Extrair scores combinados dos sinais
        combined_scores = {sym: data['details']['combined_value'] for sym, data in signals.items()}
        weights_dict, reason = self.allocator.allocate(combined_scores)
        logger.info(f"Alocação alvo: {weights_dict}")
        logger.info(f"Razão: {reason}")
        # Converter para Series
        weights_series = pd.Series(index=self.symbols, data=0.0)
        for sym, w in weights_dict.items():
            weights_series[sym] = w
        return weights_series

    def rebalance_portfolio(self, target_weights: pd.Series, prices: Dict[str, float], current_positions: pd.Series):
        """Executa ordens para ajustar as posições aos pesos alvo."""
        portfolio_value = self.get_portfolio_value(prices, current_positions)
        # Calcular quantidades alvo (fracionadas)
        target_qty_frac = {}
        for symbol in target_weights.index:
            if symbol not in prices or prices[symbol] is None:
                continue
            target_qty_frac[symbol] = (target_weights[symbol] * portfolio_value) / prices[symbol]

        # Para cada símbolo, comparar com posição atual
        for symbol in self.symbols:
            current_qty = current_positions.get(symbol, 0.0)
            target_frac = target_qty_frac.get(symbol, 0.0)
            diff_value = abs(target_frac - current_qty) * prices.get(symbol, 1)

            if diff_value < self.rebalance_threshold * portfolio_value:
                logger.info(f"{symbol}: posição já alinhada (diferença pequena).")
                continue

            if target_frac > current_qty:
                # Comprar
                qty_needed = target_frac - current_qty
                if qty_needed < 0.01:
                    logger.info(f"{symbol}: quantidade muito pequena para comprar ({qty_needed:.2f})")
                    continue
                # Arredondar para inteiro (ordens bracket exigem ações inteiras)
                qty_int = int(round(qty_needed))
                if qty_int < 1:
                    logger.info(f"{symbol}: quantidade arredondada para {qty_int} - ignorar")
                    continue
                logger.info(f"Comprar {qty_int} {symbol} (necessário {qty_needed:.2f})")
                # Verificar exposição
                if not self.risk_agent.check_exposure(symbol, prices[symbol], qty_int):
                    continue
                # Calcular stop-loss e take-profit
                stop_price = prices[symbol] * (1 - STOP_LOSS_PCT)
                # Garantir que stop_price seja pelo menos preço - 0.01 (exigência Alpaca)
                if prices[symbol] - stop_price < 0.01:
                    stop_price = prices[symbol] - 0.01
                take_profit_price = prices[symbol] * (1 + TAKE_PROFIT_PCT)
                # Enviar ordem bracket com stop-loss e take-profit
                order = self.broker.submit_bracket_order(
                    symbol=symbol,
                    qty=qty_int,
                    side=OrderSide.BUY,
                    stop_loss_price=round(stop_price, 2),
                    take_profit_price=round(take_profit_price, 2)
                )
                if order:
                    logger.info(f"Ordem bracket de compra enviada: {order.id}")
                else:
                    logger.error(f"Falha ao enviar ordem para {symbol}")

            elif target_frac < current_qty:
                # Vender
                qty_needed = current_qty - target_frac
                if qty_needed < 0.01:
                    logger.info(f"{symbol}: quantidade muito pequena para vender ({qty_needed:.2f})")
                    continue
                # Arredondar para inteiro (venda também pode ser fracionada, mas por consistência usamos inteiro)
                qty_int = int(round(qty_needed))
                if qty_int < 1:
                    logger.info(f"{symbol}: quantidade arredondada para {qty_int} - ignorar")
                    continue
                logger.info(f"Vender {qty_int} {symbol}")
                order = self.broker.submit_market_order(symbol, qty_int, OrderSide.SELL)
                if order:
                    logger.info(f"Ordem de venda enviada: {order.id}")
                    # Cancelar stop-loss existente (opcional)
                    self.risk_agent.cancel_orders(symbol)

    def run_once(self):
        """Executa uma iteração do ciclo de rebalanceamento."""
        logger.info("=" * 50)
        logger.info("Iniciando ciclo de rebalanceamento")
        # 1. Obter preços atuais
        prices = self.get_current_prices()
        if not any(prices.values()):
            logger.error("Não foi possível obter preços. A abortar.")
            return

        # 2. Obter posições atuais
        current_positions = self.get_current_positions()
        logger.info(f"Posições atuais: {current_positions.to_dict()}")

        # 3. Garantir dados e obter sinais
        signals = self.collect_signals(prices)

        # 4. Calcular pesos alvo
        target_weights = self.calculate_target_weights(signals)

        # 5. Rebalancear
        self.rebalance_portfolio(target_weights, prices, current_positions)

        logger.info("Ciclo concluído.\n")

    def run_loop(self, interval_seconds: int = 3600):
        """Executa em loop."""
        logger.info(f"Iniciando loop de rebalanceamento para {self.symbols} a cada {interval_seconds}s")
        while True:
            self.run_once()
            time.sleep(interval_seconds)

if __name__ == "__main__":
    import sys
    orchestrator = PortfolioOrchestrator(
        confidence_threshold=0.3,
        allocation_method="markowitz",
        rebalance_threshold=0.05
    )
    if len(sys.argv) > 1 and sys.argv[1] == "loop":
        orchestrator.run_loop()
    else:
        orchestrator.run_once()
