import time
import logging
from typing import List
from tools.database import get_prices
from tools.market_data import update_market_data
from config.settings import DATA_UPDATE_INTERVAL_SECONDS, DATA_UPDATE_DAYS_BACK

logger = logging.getLogger(__name__)

# Dicionário para controlar última atualização por símbolo
_last_update = {}
_MIN_UPDATE_INTERVAL = DATA_UPDATE_INTERVAL_SECONDS

def ensure_data(symbol: str, min_records: int = 50, force: bool = False) -> bool:
    """
    Garante que existem pelo menos min_records para o símbolo.
    Se não, tenta atualizar (respeitando intervalo mínimo).
    Retorna True se dados suficientes, False caso contrário.
    """
    # Verificar dados existentes
    df = get_prices(symbol)
    if len(df) >= min_records:
        logger.debug(f"{symbol} já tem {len(df)} registos (suficiente).")
        return True

    logger.info(f"{symbol} tem apenas {len(df)} registos. Necessário pelo menos {min_records}.")

    # Verificar se já atualizámos recentemente
    last = _last_update.get(symbol, 0)
    if time.time() - last < _MIN_UPDATE_INTERVAL and not force:
        logger.warning(f"Última atualização de {symbol} foi há menos de {_MIN_UPDATE_INTERVAL/60:.0f} minutos. Aguardar.")
        return False

    # Tentar atualizar
    try:
        update_market_data(symbol, days_back=DATA_UPDATE_DAYS_BACK)
        _last_update[symbol] = time.time()
        # Verificar novamente
        df = get_prices(symbol)
        if len(df) >= min_records:
            logger.info(f"{symbol} agora tem {len(df)} registos após atualização.")
            return True
        else:
            logger.error(f"A atualização não trouxe dados suficientes para {symbol}.")
            return False
    except Exception as e:
        logger.error(f"Erro ao atualizar {symbol}: {e}")
        return False
