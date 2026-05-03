import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from bus.redis_bus import RedisBus
from db.database import get_engine, get_session_factory, init_db
from db.crud import DBWriter
from api.routes.ws_routes import dashboard_manager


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

    db_engine = get_engine()
    app.state.db_engine = db_engine
    app.state.db_session_factory = get_session_factory(db_engine)
    app.state.db_writer = DBWriter(app.state.db_session_factory, ws_manager=dashboard_manager)

    async def _snapshot_loop():
        while True:
            await asyncio.sleep(30)
            db_writer = app.state.db_writer
            registry = app.state.registry
            hermes = app.state.hermes
            ceo = app.state.ceo
            if db_writer and registry:
                agents = [
                    hermes.info, ceo.info,
                    *[a.info for a in registry.list_all()],
                ]
                await db_writer.save_agent_snapshot(agents)

    @app.on_event("startup")
    async def startup():
        await app.state.bus.connect()
        await init_db(app.state.db_engine)
        asyncio.create_task(_snapshot_loop())

    @app.on_event("shutdown")
    async def shutdown():
        await app.state.bus.close()
        await app.state.db_engine.dispose()

    from api.routes.hermes_routes import router as hermes_router
    from api.routes.task_routes import router as task_router
    from api.routes.ws_routes import router as ws_router
    from api.routes.dashboard_routes import router as dashboard_router

    app.include_router(hermes_router)
    app.include_router(task_router)
    app.include_router(ws_router)
    app.include_router(dashboard_router)

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": "0.1.0"}

    return app