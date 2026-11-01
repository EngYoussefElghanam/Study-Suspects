"""Safe scaffold: unimplemented endpoints fail explicitly, never pretend persistence/auth."""
from fastapi import APIRouter, HTTPException
from typing import Annotated

from fastapi import Depends

from app.api.auth import CurrentUser, get_current_user
router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "study-suspects-api"}


@router.get("/api/me", response_model=CurrentUser)
async def get_my_profile(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    return user

def todo() -> None:
    raise HTTPException(
        status_code=501,
        detail={"error_code": "NOT_IMPLEMENTED", "message": "Integration pending. See docs/team."},
    )


@router.post("/api/documents/upload", status_code=201)
def upload_document() -> None:
    todo()


@router.get("/api/documents/{document_id}/concepts")
def concepts(document_id: str) -> None:
    todo()


@router.put("/api/concepts/{concept_id}")
def update_concept(concept_id: str) -> None:
    todo()


@router.post("/api/rounds/start")
def start_round() -> None:
    todo()


@router.get("/api/rounds/{round_id}")
def get_round(round_id: str) -> None:
    todo()


@router.post("/api/rounds/{round_id}/ask")
def ask(round_id: str) -> None:
    todo()


@router.post("/api/rounds/{round_id}/submit")
def submit(round_id: str) -> None:
    todo()


@router.post("/api/rounds/{round_id}/dispute")
def dispute(round_id: str) -> None:
    todo()
