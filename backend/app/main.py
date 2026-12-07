import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.database.connection import init_db
from app.api.health import router as health_router
from app.api.personality import router as personality_router
from app.api.chat import router as chat_router
from app.api.memory import router as memory_router
from app.api.voice import router as voice_router
from app.api.events import events_router
from app.api.perception import perception_router
from app.api.vision import vision_router
from app.api.tools import tools_router
from app.api.agent import agent_router
from app.api.commands import commands_router
from app.api.development import development_router
from app.api.git import git_router
from app.api.websocket import router as websocket_router
from app.events.scheduler import event_scheduler
from app.perception.manager import perception_manager

# Configuración de Logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s : %(message)s"
)
logger = logging.getLogger("zelda")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Iniciando {settings.APP_NAME} v{settings.APP_VERSION} ({settings.APP_ENV})...")
    init_db()
    event_scheduler.start()
    perception_manager.start()
    yield
    perception_manager.stop()
    event_scheduler.stop()
    logger.info(f"Cerrando {settings.APP_NAME}...")


app = FastAPI(
    title=f"{settings.APP_NAME} API",
    version=settings.APP_VERSION,
    description="API y Cerebro Modular para el Asistente Virtual Zelda",
    lifespan=lifespan
)

# Configuración de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclusión de Routers
app.include_router(health_router)
app.include_router(personality_router)
app.include_router(memory_router)
app.include_router(voice_router)
app.include_router(events_router)
app.include_router(perception_router)
app.include_router(vision_router)
app.include_router(tools_router)
app.include_router(agent_router)
app.include_router(commands_router)
app.include_router(development_router)
app.include_router(git_router)
app.include_router(chat_router)
app.include_router(websocket_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
        "docs_url": "/docs",
        "health_url": "/health"
    }
