"""
Zlecenie.net - Main Application
Portal B2B/B2C z systemem escrow i weryfikacją firm
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import time

from app.core.config import settings
from app.core.database import engine
from app.api.v1 import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"📍 Environment: {settings.ENVIRONMENT}")
    yield
    # Shutdown
    print("👋 Shutting down...")
    await engine.dispose()


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="""
## Zlecenie.net - Portal Zleceń B2B/B2C

Platforma łącząca zleceniodawców z wykonawcami, oferująca:

- 🔐 **System Escrow** - bezpieczne płatności z depozytem
- ✅ **Weryfikacja firm** - integracja z REGON/KRS
- 🤖 **AI-powered** - inteligentne formularze i kategoryzacja
- 📊 **Quality Scoring** - ocena jakości ogłoszeń
- 🏢 **Tryby B2B/B2C** - filtrowanie po typie użytkownika

### Autoryzacja
Wszystkie chronione endpointy wymagają tokena JWT w nagłówku:
```
Authorization: Bearer <access_token>
```
    """,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"]
        })
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Błąd walidacji danych",
            "details": errors
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    if settings.DEBUG:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Wewnętrzny błąd serwera",
                "detail": str(exc)
            }
        )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "Wewnętrzny błąd serwera"}
    )


# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for container orchestration."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "Portal Zleceń B2B/B2C z systemem escrow",
        "docs": "/docs" if settings.DEBUG else None,
        "api": settings.API_V1_PREFIX
    }


# Stats endpoint
@app.get("/stats", tags=["Stats"])
async def get_stats():
    """Get platform statistics."""
    # In production, these would come from database
    return {
        "total_orders": 1234,
        "active_orders": 456,
        "total_users": 5678,
        "verified_businesses": 890,
        "completed_orders": 9012,
        "total_value_pln": 12345678.90
    }
