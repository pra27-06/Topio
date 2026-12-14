from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.blueprints import router as blueprints_router
from app.api.v1.chat import router as chat_router
from app.api.v1.college import router as college_router
from app.api.v1.exports import router as exports_router
from app.api.v1.generate import router as generate_router
from app.api.v1.ingest import router as ingest_router
from app.api.v1.library import router as library_router
from app.api.v1.quota import router as quota_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(ingest_router)
api_router.include_router(generate_router)
api_router.include_router(blueprints_router)
api_router.include_router(exports_router)
api_router.include_router(quota_router)
api_router.include_router(chat_router)
api_router.include_router(college_router)
api_router.include_router(library_router)


@api_router.get("/ping")
def ping() -> dict[str, str]:
    return {"status": "v1-ready"}
