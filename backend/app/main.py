import logging
from contextlib import asynccontextmanager
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.ai.provider import check_ai_status
from app.config import settings
from app.database import db_session, init_db
from app.routers.admin_routes import admin_routes
from app.routers.ai_routes import ai_routes
from app.routers.auth_routes import auth_routes
from app.routers.clinician_routes import clinician_routes
from app.routers.document_routes import document_routes
from app.routers.profile_routes import profile_routes
from app.routers.record_routes import record_routes
from app.routers.reminder_routes import reminder_routes
from app.routers.share_routes import share_routes

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("jeevacare")


@asynccontextmanager
async def lifespan(_app: Starlette):
    init_db()
    logger.info("JeevaCare backend initialised (local-first mode)")
    yield


async def health_check(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "app": settings.app_name, "version": settings.app_version})


async def system_status(_request: Request) -> JSONResponse:
    with db_session() as conn:
        ai_status = check_ai_status(conn)
    return JSONResponse(
        {
            "app": settings.app_name,
            "version": settings.app_version,
            "database": "sqlite_ok",
            "ai": ai_status,
        }
    )


async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


routes = [
    Route("/api/v1/health", health_check, methods=["GET"]),
    Route("/api/v1/system/status", system_status, methods=["GET"]),
    *auth_routes,
    *profile_routes,
    *document_routes,
    *record_routes,
    *reminder_routes,
    *ai_routes,
    *share_routes,
    *clinician_routes,
    *admin_routes,
]

app = Starlette(
    debug=False,
    routes=routes,
    lifespan=lifespan,
    exception_handlers={HTTPException: http_exception_handler},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
