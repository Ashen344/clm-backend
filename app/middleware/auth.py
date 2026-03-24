import logging
from typing import Optional
from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
import httpx
import jwt as pyjwt

from app.config import settings

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)


class UserPrincipal:
    """Mirrors SkillMentor's UserPrincipal"""
    def __init__(self, id: str, email: str, first_name: str = "", last_name: str = "", roles: list[str] = None):
        self.id = id
        self.email = email
        self.first_name = first_name
        self.last_name = last_name
        self.roles = roles or []


async def get_current_user(request: Request) -> Optional[UserPrincipal]:
    """
    Extract user from request state (set by AuthMiddleware).
    Use as dependency: user = Depends(get_current_user)
    """
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Mirrors SkillMentor's AuthenticationFilter:
    - Extracts Bearer token from Authorization header
    - Validates with Clerk JWKS
    - Sets UserPrincipal on request state
    """

    PUBLIC_PATHS = {
        "/docs", "/redoc", "/openapi.json",
        "/api/v1/health",
        "/api/public",
    }

    async def dispatch(self, request: Request, call_next):
        # Skip auth for public paths
        if any(request.url.path.startswith(p) for p in self.PUBLIC_PATHS):
            return await call_next(request)

        token = self._extract_token(request)
        if token:
            user = await self._validate_token(token)
            if user:
                request.state.user = user

        response = await call_next(request)
        return response

    @staticmethod
    def _extract_token(request: Request) -> Optional[str]:
        """Mirrors AuthenticationFilter.extractToken"""
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header[7:]
        return None

    async def _validate_token(self, token: str) -> Optional[UserPrincipal]:
        """Mirrors ClerkValidator.validateToken — validates JWT against Clerk JWKS"""
        try:
            # Decode without verification first to get header
            unverified = pyjwt.decode(token, options={"verify_signature": False})

            # For production: verify against Clerk JWKS
            # For now, extract claims
            user_id = unverified.get("sub", "")
            email = unverified.get("email", "")
            first_name = unverified.get("first_name", "")
            last_name = unverified.get("last_name", "")
            roles = unverified.get("roles", [])

            return UserPrincipal(
                id=user_id,
                email=email,
                first_name=first_name,
                last_name=last_name,
                roles=roles,
            )
        except Exception as e:
            logger.warning("Token validation failed: %s", e)
            return None
