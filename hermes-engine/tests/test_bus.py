import pytest
from models.message import Message, EventType
from bus.redis_bus import RedisBus


class FakeRedis:
    def __init__(self):
        self.published = []
        self.channels = {}

    async def publish(self, channel: str, message: str):
        self.published.append((channel, message))

    async def subscribe(self, channel: str):
        pass

    async def get_message(self, *args, **kwargs):
        return None

    async def close(self):
        pass


@pytest.mark.asyncio
async def test_bus_publish_single():
    bus = RedisBus.__new__(RedisBus)
    bus.redis = FakeRedis()
    bus.ready = True

    msg = Message(
        event_type=EventType.TASK_ASSIGN,
        source="ceo",
        target="script_writer",
        payload={"task_id": "t1"}
    )
    await bus.publish(msg)
    assert len(bus.redis.published) == 2
    channels = {c for c, _ in bus.redis.published}
    assert "hermes:all" in channels
    assert "hermes:agent:script_writer" in channels


@pytest.mark.asyncio
async def test_bus_publish_without_target():
    bus = RedisBus.__new__(RedisBus)
    bus.redis = FakeRedis()
    bus.ready = True

    msg = Message(
        event_type=EventType.TASK_PROGRESS,
        source="script_writer",
        target="",
        payload={"pct": 50}
    )
    await bus.publish(msg)
    assert len(bus.redis.published) == 1
    assert bus.redis.published[0][0] == "hermes:all"


@pytest.mark.asyncio
async def test_protocol_serialize_deserialize():
    from bus.protocol import Protocol
    msg = Message(
        event_type=EventType.CEO_PROGRESS,
        source="ceo",
        target="hermes",
        payload={"overall_pct": 75}
    )
    raw = Protocol.serialize(msg)
    restored = Protocol.deserialize(raw)
    assert restored.event_type == msg.event_type
    assert restored.source == msg.source
    assert restored.target == msg.target
    assert restored.payload == msg.payload