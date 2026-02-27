from app.exchanges import exchange

class Binance(exchange.Exchange):
    def __init__(self):
        super().__init__()

    async def startup(self):
        pass
    
    async def shutdown(self):
        pass