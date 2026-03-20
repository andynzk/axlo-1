import os

from dotenv import load_dotenv
from redis import ConnectionError, DataError, Redis

load_dotenv()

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
        stream_topic = stream_topic.upper()
        response = None
        try:
            response = self.client.xadd(stream_topic, {"data": data})
        except DataError:
            print(f"Could not push data to topic {stream_topic}")
            return b''
        return response

# Singleton
redis = RedisLayer()
