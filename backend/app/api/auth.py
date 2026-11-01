
import httpx

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    supabase_url: str = ""
    supabase_publishable_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


class CurrentUser(BaseModel):
    id: str
    email: str | None = None


bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
) -> CurrentUser:

    # 1. A token must be supplied.
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. Read the project's configuration.
    settings = Settings()

    if not (
        settings.supabase_url
        and settings.supabase_publishable_key
    ):
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured",
        )

    # 3. Ask Supabase to verify this access token.
    url = (
        settings.supabase_url.rstrip("/")
        + "/auth/v1/user"
    )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                url,
                headers={
                    "apikey": settings.supabase_publishable_key,
                    "Authorization": (
                        f"Bearer {credentials.credentials}"
                    ),
                },
            )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable",
        )

    # 4. Reject invalid or expired tokens.
    if response.status_code in (400, 401, 403):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=503,
            detail="Authentication verification failed",
        )

    # 5. Obtain the VERIFIED user's identity.
    try:
        data = response.json()
    except ValueError:
        raise HTTPException(
            status_code=503,
            detail="Invalid authentication response",
        )

    if not isinstance(data, dict) or not isinstance(
        data.get("id"), str
    ) or not data["id"]:
        raise HTTPException(
            status_code=503,
            detail="Invalid authentication response",
        )

    email = data.get("email")

    return CurrentUser(
        id=data["id"],
        email=email if isinstance(email, str) else None,
    )
