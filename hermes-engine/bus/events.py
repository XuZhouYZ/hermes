CHANNEL_ALL = "hermes:all"
CHANNEL_HERMES = "hermes:direct:hermes"
CHANNEL_CEO = "hermes:direct:ceo"


def agent_channel(target: str) -> str:
    return f"hermes:agent:{target}"


def channels_for(target: str) -> list[str]:
    channels = [CHANNEL_ALL]
    if target:
        channels.append(agent_channel(target))
    return channels