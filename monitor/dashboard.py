class Dashboard:
    def render(self, price, balance, pnl, signal):
        print('----- DASHBOARD -----')
        print(f'Price: {price} | Balance: {balance} | PnL: {pnl} | Signal: {signal}')
