class StrategyEngine:
    def __init__(self, name, settings):
        self.name = name
        self.settings = settings

    def generate_signal(self, market_data):
        try:
            data = market_data.get('data', [])
            if not data or len(data) < 3:
                return {'action':'HOLD','strength':0,'reason':'no-data'}
            last = data[-1][4]
            prev = data[-2][4]
            if last > prev:
                return {'action':'BUY','strength':0.6,'reason':'momentum'}
            elif last < prev:
                return {'action':'SELL','strength':0.4,'reason':'momentum'}
            return {'action':'HOLD','strength':0,'reason':'flat'}
        except Exception:
            return {'action':'HOLD','strength':0,'reason':'error'}
