import json
import logging
import pickle
from typing import Any, Dict, Optional

import redis

from nba_system.config.settings import settings

logger = logging.getLogger(__name__)


class FeatureCache:
    FEATURE_TTL = 3600
    SCORE_TTL = 300

    def __init__(self):
        self._client: Optional[redis.Redis] = None
        self._connected = False

    def connect(self):
        if self._connected and self._client:
            try:
                self._client.ping()
                return
            except redis.RedisError:
                self._connected = False

        if not self._tcp_check(settings.redis_host, settings.redis_port):
            self._connected = False
            self._client = None
            logger.warning("Redis not reachable at %s:%s. Cache disabled.",
                           settings.redis_host, settings.redis_port)
            return

        try:
            self._client = redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                password=settings.redis_password,
                socket_timeout=settings.redis_socket_timeout,
                socket_connect_timeout=settings.redis_socket_timeout,
                decode_responses=False,
                health_check_interval=30,
            )
            self._client.ping()
            self._connected = True
            logger.info("Connected to Redis at %s:%s",
                        settings.redis_host, settings.redis_port)
        except redis.RedisError as e:
            self._connected = False
            logger.warning("Redis connection failed: %s. Cache disabled.", e)
            self._client = None

    def _tcp_check(self, host: str, port: int, timeout: float = 2.0) -> bool:
        import socket
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            return False

    def disconnect(self):
        if self._client:
            try:
                self._client.close()
            except redis.RedisError:
                pass
        self._connected = False
        self._client = None

    def _build_key(self, customer_id: str, key_type: str = "features") -> str:
        return f"feature:{customer_id}"

    def get_features(self, customer_id: str) -> Optional[Dict[str, Any]]:
        if not self._connected or not self._client:
            return None
        try:
            key = self._build_key(customer_id, "features")
            data = self._client.get(key)
            if data:
                return pickle.loads(data)
            return None
        except redis.RedisError as e:
            logger.warning("Cache GET error for customer %s: %s", customer_id, e)
            return None

    def set_features(self, customer_id: str, features: Dict[str, Any]):
        if not self._connected or not self._client:
            return
        try:
            key = self._build_key(customer_id, "features")
            self._client.setex(
                key,
                self.FEATURE_TTL,
                pickle.dumps(features),
            )
            logger.debug("Cached features for customer %s (TTL=%s)", customer_id, self.FEATURE_TTL)
        except redis.RedisError as e:
            logger.warning("Cache SET error for customer %s: %s", customer_id, e)

    def invalidate_features(self, customer_id: str):
        if not self._connected or not self._client:
            return
        try:
            key = self._build_key(customer_id, "features")
            self._client.delete(key)
        except redis.RedisError as e:
            logger.warning("Cache DELETE error for customer %s: %s", customer_id, e)

    def get_model_scores(self, customer_id: str) -> Optional[Dict[str, float]]:
        if not self._connected or not self._client:
            return None
        try:
            key = f"score:{customer_id}"
            data = self._client.get(key)
            if data:
                return json.loads(data)
            return None
        except (redis.RedisError, json.JSONDecodeError) as e:
            logger.warning("Cache GET scores error for customer %s: %s", customer_id, e)
            return None

    def set_model_scores(self, customer_id: str, scores: Dict[str, float]):
        if not self._connected or not self._client:
            return
        try:
            key = f"score:{customer_id}"
            self._client.setex(
                key,
                self.SCORE_TTL,
                json.dumps(scores),
            )
        except redis.RedisError as e:
            logger.warning("Cache SET scores error for customer %s: %s", customer_id, e)

    @property
    def is_connected(self) -> bool:
        return self._connected


feature_cache = FeatureCache()
