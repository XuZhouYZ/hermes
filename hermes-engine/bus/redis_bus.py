import asyncio
import logging
from typing import AsyncGenerator

import redis.asyncio as redis

from models.message import Message, EventType
from bus.events import channels_for

logger = logging.getLogger(__name__)


class RedisBus:
    """Redis Pub/Sub message bus for Hermes swarm agent communication."""

    def __init__(self):
        self.redis: redis.Redis | None = None
        self.pubsub: redis.client.PubSub | None = None
        self.ready = False

    async def connect(self, redis_url: str = "redis://localhost:6379") -> None:
        """Connect to Redis and mark the bus as ready."""
        self.redis = redis.from_url(redis_url, decode_responses=True)
        await self.redis.ping()
        self.ready = True
        logger.info("RedisBus connected to %s", redis_url)

    async def publish(self, msg: Message) -> None:
        """Publish a message to all relevant channels."""
        if not self.ready or self.redis is None:
            raise RuntimeError("RedisBus is not connected. Call connect() first.")

        raw = msg.model_dump_json()
        channels = channels_for(msg.target)

        for channel in channels:
            await self.redis.publish(channel, raw)
            logger.debug("Published to %s: %s", channel, msg.id)

    async def subscribe(self, channel: str) -> AsyncGenerator[Message, None]:
        """Subscribe to a channel and yield parsed Messages."""
        if not self.ready or self.redis is None:
            raise RuntimeError("RedisBus is not connected. Call connect() first.")

        async with self.redis.pubsub() as pubsub:
            await pubsub.subscribe(channel)
            logger.info("Subscribed to %s", channel)

            try:
                while True:
                    raw_message = await pubsub.get_message(
                        ignore_subscribe_messages=True,
                        timeout=1.0,
                    )
                    if raw_message is not None:
                        try:
                            msg = Message.model_validate_json(
                                raw_message["data"]
                            )
                            yield msg
                        except Exception:
                            logger.exception(
                                "Failed to deserialize message from %s", channel
                            )
                            continue
                    await asyncio.sleep(0)
            except asyncio.CancelledError:
                logger.info("Subscription to %s cancelled", channel)
            finally:
                await pubsub.unsubscribe(channel)

    async def close(self) -> None:
        """Close the Redis connection and clean up."""
        self.ready = False
        if self.pubsub is not None:
            await self.pubsub.close()
            self.pubsub = None
        if self.redis is not None:
            await self.redis.close()
            self.redis = None
            logger.info("RedisBus closed")