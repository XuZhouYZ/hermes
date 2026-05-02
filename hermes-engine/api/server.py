from hermes.agent import HermesAgent
from ceo.agent import CEOAgent
from swarm.registry import AgentRegistry
from swarm.roles.script_writer import ScriptWriterAgent
from swarm.roles.creative import CreativeAgent
from swarm.roles.designer import DesignerAgent
from swarm.roles.voice import VoiceAgent
from swarm.roles.editor import EditorAgent
from swarm.roles.publisher import PublisherAgent
from swarm.roles.data_analyst import DataAnalystAgent
from swarm.roles.project_manager import ProjectManagerAgent
from swarm.roles.developer import DeveloperAgent
from swarm.roles.generalist import GeneralistAgent
from api.app_factory import create_app


def create_full_app():
    hermes = HermesAgent()
    ceo = CEOAgent()
    registry = AgentRegistry()
    registry.register(ScriptWriterAgent())
    registry.register(CreativeAgent())
    registry.register(DesignerAgent())
    registry.register(VoiceAgent())
    registry.register(EditorAgent())
    registry.register(PublisherAgent())
    registry.register(DataAnalystAgent())
    registry.register(ProjectManagerAgent())
    registry.register(DeveloperAgent())
    registry.register(GeneralistAgent())
    return create_app(hermes, ceo, registry)


app = create_full_app()