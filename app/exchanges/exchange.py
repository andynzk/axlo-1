from abc import ABC, abstractmethod

class Exchange(ABC):
    """Define the supported endpoints for an exchange"""

    def __init__(self):
        self._subscribed_topics = set()
        self._symbols = set()

    @property
    def subscriptions(self) -> set:
        """Return live subscriptions"""
        return self._subscribed_topics

    @property
    def symbols(self) -> set:
        return self._symbols

    @abstractmethod
    async def startup(self):
        pass

    @abstractmethod
    async def shutdown(self):
        pass

    @abstractmethod
    async def add_market_streams(self):
        pass
