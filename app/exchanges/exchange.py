class Exchange:
    """Define the supported endpoints for an exchange"""
    markets = ["BTC/USDT",
               "ETH/USDT",
               "SOL/USDT",]
    
    def __init__(self):
        self._rate_limit = None

    @property
    def rate_limit(self) -> int:
        return self._rate_limit

    @rate_limit.setter
    def rate_limit(self, value: int) -> None:
        self._rate_limit = value

    async def startup(self):
        raise NotImplementedError
    
    async def shutdown(self):
        raise NotImplementedError
