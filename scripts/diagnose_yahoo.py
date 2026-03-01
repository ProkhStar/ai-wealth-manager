from tools.market_data import fetch_from_yahoo
from datetime import datetime, timedelta

end = datetime.now()
start = end - timedelta(days=60)
df = fetch_from_yahoo("AAPL", start, end)
print(f"Registos Yahoo: {len(df)}")
if not df.empty:
    print(df[['timestamp', 'close']].head())
    print(df[['timestamp', 'close']].tail())
