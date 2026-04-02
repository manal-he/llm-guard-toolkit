import time
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger
from app.config import get_settings


class SecurityMiddleware(BaseHTTPMiddleware):
    """Middleware de securite pour l'API."""

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()

        # Verification de la cle API (si configuree)
        if settings.API_KEY:
            api_key = request.headers.get("X-API-Key")
            if request.url.path not in ("/health", "/docs", "/openapi.json", "/redoc"):
                if api_key != settings.API_KEY:
                    raise HTTPException(status_code=401, detail="Cle API invalide")

        # Logging de la requete
        start = time.perf_counter()
        logger.info(f"{request.method} {request.url.path}")

        response = await call_next(request)

        duration = (time.perf_counter() - start) * 1000
        logger.info(
            f"{request.method} {request.url.path} -> {response.status_code} ({duration:.2f}ms)"
        )
        response.headers["X-Processing-Time-Ms"] = f"{duration:.2f}"

        return response
