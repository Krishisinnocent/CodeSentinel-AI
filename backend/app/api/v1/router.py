from fastapi import APIRouter
from app.api.v1.endpoints import health
from app.api.v1.endpoints import analysis, findings, repositories, audits

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(repositories.router, tags=["Repositories"])
api_router.include_router(analysis.router, tags=["Analyses"])
api_router.include_router(findings.router, tags=["Findings"])
api_router.include_router(audits.router, tags=["Audits"])
