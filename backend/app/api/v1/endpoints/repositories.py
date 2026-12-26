from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.project import Project
from app.models.repository import Repository
from app.schemas.repository import RepositoryCreate, RepositoryResponse
from app.services.repository_service import get_or_create_default_project

router = APIRouter()


# -------------------------------------------------------------------------
# CREATE: Register a new repository
# -------------------------------------------------------------------------
@router.post(
    "/repositories",
    response_model=RepositoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create repository",
    description="Registers a new GitHub repository for analysis under a project.",
)
@router.post(
    "/repository",
    response_model=RepositoryResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def create_repository(
    repo_in: RepositoryCreate,
    db: Session = Depends(get_db),
) -> Repository:
    # Resolve project_id
    if repo_in.project_id is not None:
        project = db.query(Project).filter(Project.id == repo_in.project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project with ID {repo_in.project_id} not found.",
            )
        project_id = project.id
    else:
        project = get_or_create_default_project(db)
        project_id = project.id

    # Check for duplicate repository URL within the project
    existing_repo = (
        db.query(Repository)
        .filter(
            Repository.project_id == project_id,
            Repository.github_url == repo_in.github_url,
        )
        .first()
    )
    if existing_repo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Repository with URL '{repo_in.github_url}' is already registered in this project.",
        )

    repository = Repository(
        project_id=project_id,
        github_url=repo_in.github_url,
        name=repo_in.name,
        owner=repo_in.owner,
        branch=repo_in.branch,
        language=repo_in.language,
    )
    db.add(repository)
    db.commit()
    db.refresh(repository)
    return repository


# -------------------------------------------------------------------------
# READ: List all repositories with optional filtering and pagination
# -------------------------------------------------------------------------
@router.get(
    "/repositories",
    response_model=List[RepositoryResponse],
    status_code=status.HTTP_200_OK,
    summary="List repositories",
    description="Retrieves a list of registered repositories with optional filtering and pagination.",
)
def get_repositories(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    owner: Optional[str] = Query(None, description="Filter by repository owner"),
    language: Optional[str] = Query(None, description="Filter by primary language"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=100, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
) -> List[Repository]:
    query = db.query(Repository)
    if project_id is not None:
        query = query.filter(Repository.project_id == project_id)
    if owner is not None:
        query = query.filter(Repository.owner == owner)
    if language is not None:
        query = query.filter(Repository.language == language)
    return query.offset(skip).limit(limit).all()


# -------------------------------------------------------------------------
# READ: Get a single repository by ID
# -------------------------------------------------------------------------
@router.get(
    "/repositories/{id}",
    response_model=RepositoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get repository by ID",
    description="Returns repository details for a specific repository ID.",
)
@router.get(
    "/repository/{id}",
    response_model=RepositoryResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
def get_repository_by_id(
    id: int,
    db: Session = Depends(get_db),
) -> Repository:
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Repository with ID {id} not found.",
        )
    return repo


# -------------------------------------------------------------------------
# DELETE: Delete a repository by ID
# -------------------------------------------------------------------------
@router.delete(
    "/repositories/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete repository",
    description="Deletes a repository by its ID.",
)
@router.delete(
    "/repository/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    include_in_schema=False,
)
def delete_repository(
    id: int,
    db: Session = Depends(get_db),
) -> Response:
    repo = db.query(Repository).filter(Repository.id == id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Repository with ID {id} not found.",
        )
    db.delete(repo)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
