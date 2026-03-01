from tools.broker_api import AlpacaBroker
import logging

logging.basicConfig(level=logging.INFO)

broker = AlpacaBroker(paper=True)
account = broker.get_account()
print(f"Conta paper trading: {account.status}")
print(f"Saldo: ${account.cash}")
print(f"Equidade: ${account.equity}")
