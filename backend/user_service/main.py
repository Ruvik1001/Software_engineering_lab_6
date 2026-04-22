"""User service application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.v1.router import user_router as user_api_router
from util.db import close_client


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Close DB pool on shutdown."""
    yield
    close_client()


app = FastAPI(title="user_service", lifespan=lifespan)
app.include_router(user_api_router, prefix="/api/v1")


@app.get("/health")
def health() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}
