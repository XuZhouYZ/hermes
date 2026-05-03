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
from cloud.router import ModelRouter
from cloud.providers.nvidia_nim import NvidiaNIMProvider
from cloud.providers.deepseek import DeepSeekProvider
from cloud.providers.tongyi import TongyiProvider
from cloud.providers.zhipu import ZhipuProvider
from cloud.providers.volcengine_tts import VolcengineTTSProvider
from cloud.providers.azure_tts import AzureTTSProvider


def create_router():
    router = ModelRouter()

    # Text providers: NVIDIA NIM -> DeepSeek -> Tongyi -> Zhipu
    router.register_text(NvidiaNIMProvider())
    router.register_text(DeepSeekProvider())
    router.register_text(TongyiProvider())
    router.register_text(ZhipuProvider())

    # Image providers: NVIDIA NIM -> Tongyi
    router.register_image(NvidiaNIMProvider())
    router.register_image(TongyiProvider())

    # Speech providers: NVIDIA NIM -> Volcengine -> Azure
    router.register_speech(NvidiaNIMProvider())
    router.register_speech(VolcengineTTSProvider())
    router.register_speech(AzureTTSProvider())

    return router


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
    router = create_router()
    app = create_app(hermes, ceo, registry, router)

    # Wire DB writer into agents and router
    db_writer = app.state.db_writer
    hermes.set_db(db_writer)
    ceo.set_db(db_writer)
    router.set_db(db_writer)

    return app


app = create_full_app()