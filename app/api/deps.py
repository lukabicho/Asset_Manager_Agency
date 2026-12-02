"""This module contains FastAPI dependencies for DataBases, managers and authentication."""
from functools import lru_cache

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
import uuid
import jwt

from app.database.session import SessionLocal
from app.core.security import decode_token
from app.managers.user_manager import UserManager
from app.core.exceptions import InvalidCredentialsError, RateLimitExceededError
from app.managers.redis_manager import RedisManager
from app.managers.agency_manager import AgencyManager
from app.managers.project_manager import ProjectManager
from app.managers.mongo_manager import MongoManager
from app.managers.minio_manager import MinioManager

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_db():
    """Provides a database connection"""
    with SessionLocal() as db:
        try:
            yield db
        except Exception:
            db.rollback()
            raise

def get_user_manager(db: Session = Depends(get_db)): #Depends() is a fastapi class that ensures that get_db gets passed though. if get_db() fails, the function is not executed
    """Provides UserManager class from managers/user_manager with a database session"""
    return UserManager(db=db)

def get_current_user(token: str = Depends(oauth2_scheme), user_manager: UserManager = Depends(get_user_manager)):
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise InvalidCredentialsError("Invalid token type")

        user_id = payload.get("sub")
        if not user_id:
            raise InvalidCredentialsError("Token missing subject")

        parsed_id = uuid.UUID(user_id)
    except(jwt.PyJWTError, ValueError):
        raise InvalidCredentialsError("Invalid token Credentials")

    user = user_manager.get_user_by_id(parsed_id)
    if not user or not user.is_active:
        raise InvalidCredentialsError("User not found")

    return user

def _get_rate_limit_identity(request: Request) -> str:
    """Identify the caller by JWT user_id when authenticated, or fall back to IP."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = decode_token(token)
            if payload.get("type") == "access" and payload.get("sub"):
                return f"user:{payload['sub']}"
        except jwt.PyJWTError:
            pass  # Let get_current_user raise 401; rate limit this attempt by IP

    client_ip = request.client.host if request.client else "unknown"
    return f"ip:{client_ip}"


def rate_limit(limit: int = 10, window_seconds: int = 10):
    """Dependency factory enforcing a per-user (or per-IP on public routes) Redis rate limit."""
    def _dependency(
        request: Request,
        redis_manager: RedisManager = Depends(get_redis_manager),
    ) -> None:
        identity = _get_rate_limit_identity(request)
        route = request.scope.get("route")
        route_path = route.path if route else request.url.path
        key = f"ratelimit:{identity}:{request.method}:{route_path}"

        if redis_manager.is_rate_limited(key=key, limit=limit, window_seconds=window_seconds):
            raise RateLimitExceededError("Too many requests. Please try again later.")
    return _dependency

#lru_cache stores one manager instance per process instead of creating a new connection on every HTTP request or celery task
@lru_cache
def get_redis_manager():
    return RedisManager()

@lru_cache
def get_mongo_manager():
    return MongoManager()

@lru_cache
def get_minio_manager():
    return MinioManager()

def get_agency_manager(db: Session = Depends(get_db)):
    return AgencyManager(db)

def get_project_manager(db: Session = Depends(get_db)):
    return ProjectManager(db)