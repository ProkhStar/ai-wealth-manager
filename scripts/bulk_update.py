import logging
from tools.data_manager import ensure_data
from config.symbols import SYMBOLS
from config.settings import MIN_DATA_RECORDS

logging.basicConfig(level=logging.INFO)

for sym in SYMBOLS:
    print(f"Processando {sym}...")
    ensure_data(sym, min_records=MIN_DATA_RECORDS, force=True)
