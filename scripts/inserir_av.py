from tools.market_data import fetch_from_alpha_vantage, insert_price

df = fetch_from_alpha_vantage("AAPL", days=100)
print(f"Obtidos {len(df)} registos")

for _, row in df.iterrows():
    insert_price(
        symbol="AAPL",
        timestamp=row["timestamp"],
        open=row["open"],
        high=row["high"],
        low=row["low"],
        close=row["close"],
        volume=row["volume"],
        source="alphavantage"
    )
print("Inserção concluída.")
