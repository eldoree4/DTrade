import pandas as pd
import numpy as np

class TechnicalAnalyzer:
    @staticmethod
    def calculate_rsi(prices, period=14):
        series = pd.Series(prices)
        if len(series) < period:
            return 50
        delta = series.diff().dropna()
        up = delta.clip(lower=0).rolling(period).mean()
        down = -delta.clip(upper=0).rolling(period).mean()
        rs = up / down
        rsi = 100 - (100 / (1 + rs))
        return float(rsi.iloc[-1])
