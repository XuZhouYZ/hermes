import json
from models.message import Message, EventType


class Protocol:
    @staticmethod
    def serialize(msg: Message) -> str:
        return msg.model_dump_json()

    @staticmethod
    def deserialize(raw: str) -> Message:
        return Message.model_validate_json(raw)