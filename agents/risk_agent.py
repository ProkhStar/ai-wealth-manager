import logging
from typing import Optional
from tools.broker_api import AlpacaBroker
from alpaca.trading.enums import OrderSide
from config.settings import MAX_POSITION_SIZE, STOP_LOSS_PCT, TAKE_PROFIT_PCT, TRAILING_STOP_PCT

logger = logging.getLogger(__name__)

class RiskAgent:
    def __init__(self, broker: AlpacaBroker):
        self.broker = broker
        self.max_position_pct = MAX_POSITION_SIZE
        self.stop_loss_pct = STOP_LOSS_PCT

    def check_exposure(self, symbol: str, price: float, qty: float) -> bool:
        """Verifica se a posição excede o limite de exposição."""
        account = self.broker.get_account()
        cash = float(account.cash)
        exposure = (qty * price) / cash
        if exposure > self.max_position_pct:
            logger.warning(f"Exposição {exposure:.2%} excede máximo {self.max_position_pct:.2%}. Operação bloqueada.")
            return False
        return True

    def place_stop_loss(self, symbol: str, qty: float, entry_price: float) -> Optional[str]:
        """Coloca uma ordem stop-loss a uma percentagem abaixo do preço de entrada."""
        stop_price = entry_price * (1 - self.stop_loss_pct)
        try:
            order = self.broker.submit_stop_order(
                symbol=symbol,
                qty=qty,
                side=OrderSide.SELL,
                stop_price=round(stop_price, 2)
            )
            logger.info(f"Stop-loss colocado para {symbol} a ${stop_price:.2f} (ordem {order.id})")
            return order.id
        except Exception as e:
            logger.error(f"Erro ao colocar stop-loss: {e}")
            return None

    def place_take_profit(self, symbol: str, qty: float, entry_price: float, profit_pct: Optional[float] = None) -> Optional[str]:
        """Coloca uma ordem take-profit a uma percentagem acima do preço de entrada (opcional)."""
        if profit_pct is None:
            profit_pct = TAKE_PROFIT_PCT
        limit_price = entry_price * (1 + profit_pct)
        try:
            order = self.broker.submit_limit_order(
                symbol=symbol,
                qty=qty,
                side=OrderSide.SELL,
                limit_price=round(limit_price, 2)
            )
            logger.info(f"Take-profit colocado para {symbol} a ${limit_price:.2f} (ordem {order.id})")
            return order.id
        except Exception as e:
            logger.error(f"Erro ao colocar take-profit: {e}")
            return None

    def update_trailing_stop(self, symbol: str, position_qty: float, current_price: float, trail_pct: Optional[float] = None):
        """
        Atualiza stop-loss para trailing stop.
        NOTA: Alpaca não suporta trailing stops nativamente via API REST.
        Esta função é um placeholder.
        """
        if trail_pct is None:
            trail_pct = TRAILING_STOP_PCT
        logger.warning("Trailing stop ainda não implementado.")
        pass

    def cancel_orders(self, symbol: str, side: OrderSide = None):
        """Cancela todas as ordens abertas para um símbolo (opcionalmente filtradas por lado)."""
        orders = self.broker.get_orders(status='open')
        for order in orders:
            if order.symbol == symbol:
                if side is None or order.side == side:
                    self.broker.cancel_order(order.id)
                    logger.info(f"Ordem {order.id} cancelada.")
