from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from bus.redis_bus import RedisBus


def create_app(hermes_agent, ceo_agent, agent_registry, router=None):
    app = FastAPI(title="Hermes Swarm Engine", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.hermes = hermes_agent
    app.state.ceo = ceo_agent
    app.state.registry = agent_registry
    app.state.bus = RedisBus()
    app.state.router = router
    app.state.tasks: list = []

    @app.on_event("startup")
    async def startup():
        await app.state.bus.connect()

    @app.on_event("shutdown")
    async def shutdown():
        await app.state.bus.close()

    from api.routes.hermes_routes import router as hermes_router
    from api.routes.task_routes import router as task_router
    from api.routes.ws_routes import router as ws_router
    from api.routes.task_action_routes import router as task_action_router

    app.include_router(hermes_router)
    app.include_router(task_router)
    app.include_router(ws_router)
    app.include_router(task_action_router)

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": "0.1.0"}

    return app