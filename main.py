#!/usr/bin/env python3
"""Patched DTrade main - integrated with TradeDB, RiskManager and Dashboard
NOTE: This is a production-ready scaffold. Fill .env with credentials before running.
"""
import os
import sys
import json
import time
from datetime import datetime
from pathlib import Path

# add project root to path
ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / 'core'))
sys.path.append(str(ROOT / 'utils'))
sys.path.append(str(ROOT / 'storage'))
sys.path.append(str(ROOT / 'monitor'))

from core.broker import BrokerManager
from core.strategy import StrategyEngine
from core.risk_manager import RiskManager
from core.telegram_bot import TelegramBot
from storage.trade_db import TradeDB
from utils.logger import TradingLogger
from utils.technical_analysis import TechnicalAnalyzer
from monitor.dashboard import Dashboard

class DTrade:
    def __init__(self):
        self.version = "2.1.0-patch"
        self.root = ROOT
        self.logger = TradingLogger(log_path=str(self.root / 'logs' / 'runtime.log'))
        self.config_path = self.root / 'config'
        self.config_path.mkdir(exist_ok=True)
        self.creds_file = self.config_path / 'credentials.json'
        self.settings_file = self.config_path / 'settings.json'

        self._ensure_dirs()

        # load config
        self.credentials = self._load_json(self.creds_file) or {}
        self.settings = self._load_json(self.settings_file) or self._default_settings()

        # subsystems
        self.broker = None
        self.strategy_engine = None
        self.risk_manager = RiskManager(self.settings.get('risk_management', {}))
        self.db = TradeDB(db_path=str(self.root / 'data' / 'trades.db'))
        self.dashboard = Dashboard()
        self.telegram_bot = None

        # state
        self.trading_active = False
        self.trade_history = []
        self.daily_stats = {'profit_loss': 0.0, 'trades_count': 0}

    def _ensure_dirs(self):
        (self.root / 'logs').mkdir(exist_ok=True)
        (self.root / 'data').mkdir(exist_ok=True)
        (self.root / 'config').mkdir(exist_ok=True)

    def _load_json(self, path):
        try:
            if path.exists():
                return json.loads(path.read_text())
        except Exception as e:
            self.logger.error(f"Failed load json {path}: {e}")
        return None

    def _save_json(self, path, data):
        try:
            path.write_text(json.dumps(data, indent=2))
            return True
        except Exception as e:
            self.logger.error(f"Failed save json {path}: {e}")
            return False

    def _default_settings(self):
        return {
            'trading': {'lot_size':0.01, 'max_open_trades':3, 'risk_per_trade':1.0},
            'risk_management': {'max_daily_loss':0.03, 'max_daily_profit':0.1},
            'strategies': {'active_strategy':'Scalping Pro', 'timeframe':'5m'}
        }

    def setup_credentials_interactive(self):
        try:
            import questionary
        except Exception:
            self.logger.error('questionary not installed - please edit config/credentials.json manually')
            return
        broker = questionary.select('Pilih Broker:', choices=['Binance','Bybit','OKX','Custom']).ask()
        api_key = questionary.text('API Key:', default=self.credentials.get('api_key','')).ask()
        secret = questionary.password('Secret Key:').ask()
        tg_token = questionary.text('Telegram Token:', default=self.credentials.get('telegram_token','')).ask()
        tg_chat = questionary.text('Telegram Chat ID:', default=self.credentials.get('chat_id','')).ask()
        self.credentials = {'broker':broker,'api_key':api_key,'secret_key':secret,'telegram_token':tg_token,'chat_id':tg_chat}
        self._save_json(self.creds_file, self.credentials)
        self.logger.info('Credentials saved')

    def init_broker_and_services(self):
        if not self.credentials:
            self.logger.warn('No credentials found - broker not initialized')
            return
        try:
            self.broker = BrokerManager(self.credentials)
        except Exception as e:
            self.logger.error(f'Broker init failed: {e}')
            self.broker = None
        try:
            if self.credentials.get('telegram_token'):
                self.telegram_bot = TelegramBot(self.credentials.get('telegram_token'), self.credentials.get('chat_id'))
        except Exception as e:
            self.logger.error(f'Telegram init failed: {e}')

        try:
            bal = self.broker.get_account_balance() if self.broker else 1
            self.risk_manager.set_start_equity(bal if bal else 1)
        except Exception:
            self.risk_manager.set_start_equity(1)

    def start_auto_trade(self, symbols=['BTC/USDT']):
        if not self.broker:
            self.logger.error('Broker not initialized')
            return
        self.strategy_engine = StrategyEngine(self.settings['strategies'].get('active_strategy'), self.settings)
        self.trading_active = True
        self.logger.info('Auto trading started')
        try:
            while self.trading_active:
                for sym in symbols:
                    allowed, reason = self.risk_manager.is_trade_allowed()
                    if not allowed:
                        self.logger.error(f'Risk block: {reason}')
                        self.trading_active = False
                        break
                    md = self.broker.get_market_data(sym, timeframe=self.settings['strategies']['timeframe'])
                    signal = self.strategy_engine.generate_signal(md)
                    if signal and signal.get('action')!='HOLD':
                        result = self.execute_trade(sym, signal)
                        if result:
                            self.db.log_trade(result)
                            self._update_daily_stats(result)
                            if self.telegram_bot:
                                self.telegram_bot.send_message(self._format_trade_message(result))
                    time.sleep(1)
                try:
                    price = self.broker.get_current_price(symbols[0]) if symbols and self.broker else 0
                    bal = self.broker.get_account_balance() if self.broker else 0
                    self.dashboard.render(price, bal, self.daily_stats.get('profit_loss',0), 'AUTO')
                except Exception as e:
                    self.logger.error(f'Dashboard render error: {e}')
                time.sleep(5)
        except KeyboardInterrupt:
            self.logger.info('Stopped by user')
            self.trading_active = False

    def execute_trade(self, symbol, signal):
        try:
            account = self.broker.get_account_balance()
            pos_size = max(0.0001, account * (self.settings['trading']['risk_per_trade']/100.0))
            order = self.broker.place_order(symbol, signal['action'], pos_size, order_type=self.credentials.get('order_method','market'))
            entry = order.get('price') if isinstance(order, dict) and order.get('price') else self.broker.get_current_price(symbol)
            ts = time.time()
            time.sleep(1)
            exit_p = self.broker.get_current_price(symbol)
            profit = (exit_p - entry) * pos_size if signal['action']=='BUY' else (entry - exit_p) * pos_size
            trade = {'ts':ts,'timestamp':datetime.utcnow().isoformat(),'symbol':symbol,'side':signal['action'],'qty':pos_size,'entry':entry,'exit':exit_p,'pnl':profit,'reason':signal.get('reason','')}
            self.logger.trade(f"Executed trade: {trade}")
            return trade
        except Exception as e:
            self.logger.error(f'Execute trade failed: {e}')
            return None

    def _update_daily_stats(self, trade):
        self.daily_stats['profit_loss'] += trade.get('pnl',0)
        self.daily_stats['trades_count'] += 1

    def _format_trade_message(self, trade):
        emoji = '🟢' if trade.get('pnl',0)>0 else '🔴'
        return f"{emoji} TRADE {trade['symbol']} {trade['side']} PnL: {trade.get('pnl'):.4f}"

def main():
    bot = DTrade()
    bot.init_broker_and_services()
    if bot.credentials:
        bot.start_auto_trade(symbols=['BTC/USDT'])
    else:
        print('No credentials found. Run setup or provide config/credentials.json')

if __name__ == '__main__':
    main()
