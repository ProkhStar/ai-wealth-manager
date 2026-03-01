import logging
from tools.database import init_database, get_prices
from tools.market_data import update_market_data

logging.basicConfig(level=logging.INFO)

init_database()
update_market_data("AAPL", days_back=30)

df = get_prices("AAPL")
print(f"Registos encontrados: {len(df)}")
print(df.tail())
