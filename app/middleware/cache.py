import os

import metrics

from redis import ConnectionError, DataError, Redis

class RedisLayer:
    def __init__(self):
        self._client = None

    @property
    def client(self) -> Redis:
        """Return the cache client API"""
        return self._client

    @client.setter
    def client(self, value):
        """Set the cache client API"""
        self._client = value

    def connect(self) -> None:
        """Connect to the cache"""
        try:
            # Redis returns responses in binary format
            r = Redis(decode_responses=False).from_url(os.getenv("REDIS_URL"))
            r.ping()
        except ConnectionError:
            return None
        self.client = r
        return None

    def push_to_stream(self, stream_topic: str, data: dict[str, bytes]) -> bytes:
        """Push a protobuf message to the cache"""
        response = b''
        try:
            response = self.client.xadd(stream_topic, {"data": data})
        except DataError:
            print(f"Could not push data to topic {stream_topic}")
        return response

    def get_streams_range(self, topic, start_ts, end_ts) -> dict:
        results = []
        try:
            results = self.client.xrange(topic, start_ts, end_ts)
        except Exception:
            pass
        if not results:
            return {}
        # Remove Redis ID
        # Get value of the key data, returned as bytes
        results = list(map(lambda x: x[1][b'data'], results))
        stats = metrics.compute_stats(results)
        return {
            "ask_evolution_pct": stats.askEvolutionPct,
            "bid_evolution_pct": stats.bidEvolutionPct,
            "spread": {"min": stats.minSpread, "max": stats.maxSpread},
            "bid_imbalance_count": stats.bidImbalanceCount,
            "ask_imbalance_count": stats.askImbalanceCount
        }

# Singleton
redis = RedisLayer()
