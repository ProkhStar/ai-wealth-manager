import os
import logging
from dotenv import load_dotenv
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, StopOrderRequest, TakeProfitRequest, StopLossRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderType, OrderClass

load_dotenv()
logger = logging.getLogger(__name__)

class AlpacaBroker:
    def __init__(self, paper: bool = True):
        self.api_key = os.getenv("ALPACA_API_KEY")
        self.secret_key = os.getenv("ALPACA_SECRET_KEY")
        if not self.api_key or not self.secret_key:
            raise ValueError("ALPACA_API_KEY e ALPACA_SECRET_KEY devem estar definidas no .env")
        self.client = TradingClient(self.api_key, self.secret_key, paper=paper)

    def get_account(self):
        return self.client.get_account()

    def get_positions(self):
        return self.client.get_all_positions()

    def get_position(self, symbol: str):
        try:
            return self.client.get_open_position(symbol)
        except Exception:
            return None

    def submit_market_order(self, symbol: str, qty: float, side: OrderSide):
        order_data = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=side,
            time_in_force=TimeInForce.DAY
        )
        return self.client.submit_order(order_data)

    def submit_limit_order(self, symbol: str, qty: float, side: OrderSide, limit_price: float):
        order_data = LimitOrderRequest(
            symbol=symbol,
            qty=qty,
            side=side,
            time_in_force=TimeInForce.DAY,
            limit_price=limit_price
        )
        return self.client.submit_order(order_data)

    def submit_stop_order(self, symbol: str, qty: float, side: OrderSide, stop_price: float):
        order_data = StopOrderRequest(
            symbol=symbol,
            qty=qty,
            side=side,
            time_in_force=TimeInForce.DAY,
            stop_price=stop_price
        )
        return self.client.submit_order(order_data)

    def submit_bracket_order(self, symbol: str, qty: float, side: OrderSide,
                              entry_price: float = None,
                              stop_loss_price: float = None,
                              take_profit_price: float = None,
                              order_type: OrderType = OrderType.MARKET):
        """
        Envia uma ordem bracket com stop-loss e take-profit obrigatórios.
        Se não fornecido take_profit_price, será calculado automaticamente? Não, API exige.
        Portanto, ambos devem ser fornecidos.
        """
        if stop_loss_price is None or take_profit_price is None:
            raise ValueError("Para ordens bracket, stop_loss_price e take_profit_price são obrigatórios.")

        if order_type == OrderType.LIMIT and entry_price:
            order_data = LimitOrderRequest(
                symbol=symbol,
                qty=qty,
                side=side,
                time_in_force=TimeInForce.DAY,
                limit_price=entry_price
            )
        else:
            order_data = MarketOrderRequest(
                symbol=symbol,
                qty=qty,
                side=side,
                time_in_force=TimeInForce.DAY
            )

        order_data.stop_loss = StopLossRequest(stop_price=stop_loss_price)
        order_data.take_profit = TakeProfitRequest(limit_price=take_profit_price)
        order_data.order_class = OrderClass.BRACKET

        return self.client.submit_order(order_data)

    def cancel_order(self, order_id: str):
        return self.client.cancel_order_by_id(order_id)

    def get_orders(self, status=None):
        return self.client.get_orders(status=status)

    def close_position(self, symbol: str):
        return self.client.close_position(symbol)

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    broker = AlpacaBroker(paper=True)
    account = broker.get_account()
    print(f"Saldo: ${account.cash}")
