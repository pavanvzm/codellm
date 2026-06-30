"""
FastAPI application for the Hermes-Mimo Integration Agent.

This module sets up the main FastAPI application with all routes,
middleware, and configuration.
"""

from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, AsyncGenerator, Dict

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from src.api.routes import router as api_router
from src.core.config import get_settings
from src.core.logging_config import setup_logging
from src.services.workflow_orchestrator import WorkflowOrchestrator

if TYPE_CHECKING:
    from src.models.schemas import ActionResponse, ErrorResponse, HermesMessage  # noqa: F401


# Global orchestrator instance
orchestrator: WorkflowOrchestrator | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager for startup and shutdown events.

    Args:
        app: FastAPI application instance.

    Yields:
        None
    """
    global orchestrator

    # Startup
    setup_logging()
    orchestrator = WorkflowOrchestrator()

    yield

    # Shutdown
    if orchestrator:
        await orchestrator.cleanup()


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="Integration agent connecting Hermes messaging system with Mimo code management platform",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routes
    app.include_router(api_router, prefix="/api/v1")

    # Static files and dashboard routes
    @app.get("/", response_class=HTMLResponse, tags=["Dashboard"])
    async def dashboard():
        """Serve the visual dashboard."""
        template_path = Path(__file__).parent.parent / "templates" / "dashboard.html"
        if template_path.exists():
            return HTMLResponse(content=template_path.read_text())
        return HTMLResponse(content="<h1>Dashboard not found</h1>", status_code=404)

    @app.get("/static/{file_path:path}", tags=["Static"])
    async def static_files(file_path: str):
        """Serve static files (CSS, JS)."""
        static_path = Path(__file__).parent.parent / "static" / file_path
        if static_path.exists():
            if file_path.endswith(".css"):
                return FileResponse(static_path, media_type="text/css")
            elif file_path.endswith(".js"):
                return FileResponse(static_path, media_type="application/javascript")
            elif file_path.endswith(".html"):
                return FileResponse(static_path, media_type="text/html")
            else:
                return FileResponse(static_path)
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "File not found"}
        )

    # New endpoint for executing commands from dashboard
    @app.post(
        "/execute-command",
        tags=["Dashboard"],
    )
    async def execute_command(request: Dict[str, str]):
        """Execute a natural language command from the dashboard."""
        # Import models locally to avoid circular imports
        from src.models.schemas import ActionResponse, ErrorResponse, HermesMessage
        
        if not orchestrator:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Service not ready",
            )

        command = request.get("command", "")
        if not command:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Command is required",
            )

        message = HermesMessage(
            message_id=f"dashboard_{datetime.utcnow().timestamp()}",
            content=command,
            sender_id="dashboard_user",
        )

        response = await orchestrator.process_message(message)
        return response

    # Exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Handle uncaught exceptions."""
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "InternalServerError",
                "message": "An unexpected error occurred",
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

    # Health check endpoint
    @app.get("/health", tags=["Health"])
    async def health_check() -> Dict[str, Any]:
        """Application health check endpoint."""
        from src.integrations.hermes.client import HermesClient
        from src.integrations.mimo.client import MimoClient

        hermes_client = HermesClient()
        mimo_client = MimoClient()

        components = {
            "application": "healthy",
            "hermes_api": "unknown",
            "mimo_api": "unknown",
        }

        # Check external services
        hermes_health = await hermes_client.health_check()
        mimo_health = await mimo_client.health_check()

        components["hermes_api"] = "healthy" if hermes_health else "unhealthy"
        components["mimo_api"] = "healthy" if mimo_health else "unhealthy"

        overall_status = (
            "healthy"
            if all(v == "healthy" for v in components.values())
            else "degraded"
        )

        await hermes_client.close()
        await mimo_client.close()

        return {
            "status": overall_status,
            "version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat(),
            "components": components,
        }

    # Metrics endpoint
    @app.get("/metrics", tags=["Monitoring"])
    async def metrics():
        """Prometheus metrics endpoint."""
        return generate_latest()

    return app


# Create application instance
app = create_application()
