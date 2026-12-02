from fastapi import APIRouter

from app.api.v1.ingest import router as ingest_router

api_router = APIRouter()
api_router.include_router(ingest_router)


@api_router.get("/ping")
def ping() -> dict[str, str]:
    return {"status": "v1-ready"}
