class RiskManager:
    def __init__(self, cfg: dict=None):
        cfg = cfg or {}
        self.max_daily_loss = cfg.get('max_daily_loss', 0.03)
        self.max_daily_profit = cfg.get('max_daily_profit', 0.1)
        self.max_trade_risk = cfg.get('max_trade_risk', 0.01)
        self.equity_start = None
        self.daily_pl = 0.0

    def set_start_equity(self, eq):
        try:
            self.equity_start = float(eq)
        except Exception:
            self.equity_start = 1.0

    def update_daily_pl(self, new_equity):
        try:
            if not self.equity_start:
                self.equity_start = new_equity if new_equity else 1.0
            self.daily_pl = (new_equity - self.equity_start) / (self.equity_start if self.equity_start else 1)
        except Exception:
            pass

    def is_trade_allowed(self):
        if self.daily_pl <= -abs(self.max_daily_loss):
            return False, 'DAILY LOSS LIMIT REACHED'
        if self.daily_pl >= abs(self.max_daily_profit):
            return False, 'DAILY PROFIT TARGET HIT'
        return True, 'OK'
