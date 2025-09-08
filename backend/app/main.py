"""
Main FastAPI application for AI Learning Notes system.
Configures routes, middleware, and application startup/shutdown.
"""
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import structlog
import logging
import sys
from contextlib import asynccontextmanager

from app.config import settings
from app.database import create_tables, check_database_connection, engine
from app.api import auth, users, notes, ai, search


# Configure structured logging
def configure_logging():
    """Configure structured logging for the application."""
    log_level = getattr(logging, settings.LOG_LEVEL, logging.INFO)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="ISO"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )


# Configure logging
configure_logging()
logger = structlog.get_logger()

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown tasks.
    """
    # Startup
    logger.info("Starting AI Learning Notes API",
               environment=settings.ENVIRONMENT,
               debug=settings.DEBUG)
    
    # Check database connection
    if not check_database_connection():
        logger.error("Database connection failed")
        raise RuntimeError("Database connection failed")
    
    # Create tables if they don't exist
    try:
        create_tables()
        logger.info("Database tables verified/created")
        
        # Call database initialization function
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT create_initial_admin();"))
            conn.commit()
        logger.info("Database initialization completed")
    except Exception as e:
        logger.error("Failed to create database tables", error=str(e))
        raise
    
    # Verify OpenAI API key
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "your-openai-api-key-here":
        logger.warning("OpenAI API key not configured - AI features will not work")
    
    logger.info("Application startup completed")
    
    yield
    
    # Shutdown
    logger.info("Application shutting down")


# Create FastAPI application
app = FastAPI(
    title="AI Learning Notes API",
    description="AI-powered learning and notes management system with admin-controlled access",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan
)

# Add rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["*"],
)

# Add trusted host middleware in production
if not settings.DEBUG:
    app.add_middleware(
        TrustedHostMiddleware, 
        allowed_hosts=["localhost", "127.0.0.1", "*.yourdomain.com"]
    )


# Global exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with structured logging."""
    logger.warning("HTTP exception",
                   status_code=exc.status_code,
                   detail=exc.detail,
                   path=request.url.path,
                   method=request.method)
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "error_code": f"HTTP_{exc.status_code}",
            "timestamp": structlog.processors.TimeStamper(fmt="ISO")(),
            "path": request.url.path
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error("Unexpected error",
                error=str(exc),
                path=request.url.path,
                method=request.method,
                exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "error_code": "INTERNAL_ERROR",
            "timestamp": structlog.processors.TimeStamper(fmt="ISO")(),
            "path": request.url.path
        }
    )


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests."""
    start_time = structlog.processors.TimeStamper(fmt="ISO")()
    
    logger.info("Request started",
               method=request.method,
               path=request.url.path,
               query=str(request.query_params) if request.query_params else None,
               user_agent=request.headers.get("user-agent"),
               client_ip=request.client.host)
    
    response = await call_next(request)
    
    logger.info("Request completed",
               method=request.method,
               path=request.url.path,
               status_code=response.status_code,
               start_time=start_time)
    
    return response


# Include API routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(notes.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")


# Root endpoint
@app.get("/")
async def root():
    """API root endpoint with basic information."""
    return {
        "message": "AI Learning Notes API",
        "version": "1.0.0",
        "status": "operational",
        "environment": settings.ENVIRONMENT,
        "features": {
            "ai_assistance": bool(settings.OPENAI_API_KEY and settings.OPENAI_API_KEY != "your-openai-api-key-here"),
            "admin_user_creation": True,
            "notes_management": True,
            "search": True,
            "comprehensive_validation": True
        }
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    health_status = {
        "status": "healthy",
        "timestamp": structlog.processors.TimeStamper(fmt="ISO")(),
        "environment": settings.ENVIRONMENT,
        "services": {}
    }
    
    # Check database
    try:
        db_healthy = check_database_connection()
        health_status["services"]["database"] = "healthy" if db_healthy else "unhealthy"
    except Exception as e:
        health_status["services"]["database"] = f"error: {str(e)}"
    
    # Check AI service
    try:
        ai_healthy = bool(settings.OPENAI_API_KEY and settings.OPENAI_API_KEY != "your-openai-api-key-here")
        health_status["services"]["ai"] = "configured" if ai_healthy else "not_configured"
    except Exception as e:
        health_status["services"]["ai"] = f"error: {str(e)}"
    
    # Overall status
    unhealthy_services = [k for k, v in health_status["services"].items() if "unhealthy" in v or "error" in v]
    if unhealthy_services:
        health_status["status"] = "degraded"
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=health_status
        )
    
    return health_status


# API documentation customization
def custom_openapi():
    """Custom OpenAPI schema with enhanced documentation."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="AI Learning Notes API",
        version="1.0.0",
        description="""
        AI-powered learning and notes management system with comprehensive features:
        
        ## Key Features
        - **Admin-controlled user creation** - No self-registration, admins create all accounts
        - **AI-powered learning assistance** - OpenAI GPT-4o-mini integration for chat and content analysis
        - **Comprehensive notes management** - Rich text editing, categorization, tagging
        - **Advanced search** - Basic text search with filtering and suggestions
        - **Role-based access control** - Admin and user roles with appropriate permissions
        - **Real-time validation** - Comprehensive form validation and error handling
        
        ## Authentication
        Uses JWT tokens for authentication. Obtain tokens via the `/auth/login` endpoint.
        
        ## Rate Limiting
        API requests are rate-limited to prevent abuse. Current limit: 100 requests per minute per user.
        
        ## Error Handling
        All endpoints return structured error responses with appropriate HTTP status codes and detailed error messages.
        """,
        routes=app.routes,
    )
    
    # Add security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT token obtained from /auth/login endpoint"
        }
    }
    
    # Add global security requirement
    for path_item in openapi_schema["paths"].values():
        for operation in path_item.values():
            if isinstance(operation, dict) and "tags" in operation:
                # Skip auth endpoints
                if "Authentication" not in operation.get("tags", []):
                    operation["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


# Development server configuration
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG,
        log_config=None,  # Use our custom logging configuration
        access_log=False  # We handle access logs in middleware
    )