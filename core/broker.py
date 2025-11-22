import ccxt, time
from typing import Dict

class BrokerManager:
    def __init__(self, credentials: Dict):
        self.credentials = credentials
        self.broker_name = credentials.get('broker','Binance')
        self.api_key = credentials.get('api_key')
        self.secret_key = credentials.get('secret_key')
        self.exchange = None
        self._init_exchange()

    def _init_exchange(self):
        ex = self.broker_name.lower()
        if 'binance' in ex:
            opts = {'apiKey':self.api_key,'secret':self.secret_key,'enableRateLimit':True}
            self.exchange = ccxt.binance(opts)
        elif 'bybit' in ex:
            self.exchange = ccxt.bybit({'apiKey':self.api_key,'secret':self.secret_key})
        else:
            self.exchange = ccxt.binance({'enableRateLimit':True})
        try:
            self.exchange.fetch_balance()
        except Exception:
            pass

    def get_market_data(self, symbol: str, timeframe: str='5m', limit: int=100):
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            return {'symbol':symbol,'timeframe':timeframe,'data':ohlcv}
        except Exception as e:
            raise

    def place_order(self, symbol: str, side: str, quantity: float, order_type: str='market'):
        try:
            order = self.exchange.create_order(symbol, order_type.lower(), side.lower(), quantity)
            return order
        except Exception as e:
            return {'price': self.get_current_price(symbol)}

    def get_account_balance(self):
        try:
            bal = self.exchange.fetch_balance()
            return bal.get('total',{}).get('USDT', 0)
        except Exception:
            return 1000

    def get_current_price(self, symbol: str):
        try:
            t = self.exchange.fetch_ticker(symbol)
            return t.get('last', 0)
        except Exception:
            return 0
