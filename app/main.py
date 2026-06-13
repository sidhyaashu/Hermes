import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.config import settings
from app.core.database import init_db_pools, close_db_pools
from app.api import query_routes, explore_routes, memory_routes, profiling_routes, instruction_routes
from loguru import logger

from fastapi.staticfiles import StaticFiles
import os

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

# Mount outputs directory to serve data science plots
os.makedirs("outputs", exist_ok=True)
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Initializing database pools...")
    await init_db_pools()

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Closing database pools...")
    await close_db_pools()

app.include_router(query_routes.router, prefix="/api/v1", tags=["query"])
app.include_router(explore_routes.router, prefix="/api/v1", tags=["explore"])
app.include_router(memory_routes.router, prefix="/api/v1", tags=["memory"])
app.include_router(profiling_routes.router, prefix="/api/v1", tags=["profiling"])
app.include_router(instruction_routes.router, prefix="/api/v1", tags=["instructions"])

@app.get("/health")
def health_check():
    return {"status": "ok", "app_name": settings.APP_NAME}
