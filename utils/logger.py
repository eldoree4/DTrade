import logging
import os

class TradingLogger:
    def __init__(self, log_path='logs/runtime.log'):
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        logging.basicConfig(filename=log_path, level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
        self._log = logging.getLogger('DTrade')

    def info(self, msg):
        self._log.info(msg)
        print('[INFO]', msg)

    def warn(self, msg):
        self._log.warning(msg)
        print('[WARN]', msg)

    def error(self, msg):
        self._log.error(msg)
        print('[ERROR]', msg)

    def trade(self, msg):
        self._log.info('[TRADE] ' + str(msg))
        print('[TRADE]', msg)
