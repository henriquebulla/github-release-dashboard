from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models.system import System
from app.schemas.compare import CompareResult
from app.services.compare import compare_releases
from app.services.github import GitHubClient, GitHubError
from app.services import mock

router = APIRouter(tags=["compare"])
settings = get_settings()


@router.get("/systems/{system_id}/tags", response_model=list[str])
async def list_system_tags(system_id: int, db: Session = Depends(get_db)):
    system = db.get(System, system_id)
    if not system:
        raise HTTPException(404, "Sistema nao encontrado.")
    if settings.use_mock:
        return mock.mock_tags(system)
    try:
        async with GitHubClient() as gh:
            return await gh.list_tags(system.owner, system.repo)
    except GitHubError as e:
        raise HTTPException(502, str(e))


@router.get("/systems/{system_id}/compare", response_model=CompareResult)
async def compare_system(
    system_id: int,
    base: str = Query(..., description="versao base, ex: 5.0.0"),
    head: str = Query(..., description="versao head, ex: 7.0.0"),
    db: Session = Depends(get_db),
):
    system = db.get(System, system_id)
    if not system:
        raise HTTPException(404, "Sistema nao encontrado.")
    if settings.use_mock:
        return mock.mock_compare(system, base, head)
    try:
        return await compare_releases(system, base, head)
    except GitHubError as e:
        raise HTTPException(502, str(e))
