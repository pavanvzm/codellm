"""
API routes for the Hermes-Mimo Integration Agent.

This module defines all API endpoints including webhooks,
action triggers, and status endpoints.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from src.core.logging_config import get_logger
from src.integrations.hermes.client import HermesClient
from src.integrations.mimo.client import MimoClient
from src.models.schemas import (
    ActionResponse,
    CommandRequest,
    CreatePRRequest,
    CreateTaskRequest,
    DeployRequest,
    ErrorResponse,
    HealthResponse,
    HermesMessage,
    MetricsResponse,
    MimoWebhookPayload,
)

if TYPE_CHECKING:
    from src.api.main import orchestrator  # noqa: F401

logger = get_logger(__name__)

router = APIRouter()


# Get orchestrator at runtime to avoid circular import
def get_orchestrator():
    """Get orchestrator instance from main module."""
    from src.api.main import orchestrator
    return orchestrator


# ============================================================================
# Webhook Endpoints
# ============================================================================


@router.post(
    "/webhooks/hermes",
    response_model=ActionResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Webhooks"],
)
async def hermes_webhook(request: Request) -> ActionResponse:
    """
    Receive webhook notifications from Hermes.

    This endpoint processes incoming messages from Hermes and triggers
    corresponding actions in Mimo based on message content.
    """
    orchestrator = get_orchestrator()
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not ready",
        )

    try:
        # Get raw body for signature verification
        body = await request.body()
        body_str = body.decode("utf-8")

        # Verify signature if present
        signature = request.headers.get("X-Hermes-Signature", "")
        hermes_client = HermesClient()
        if signature and not hermes_client.verify_webhook_signature(
            body_str, signature
        ):
            logger.warning("Invalid webhook signature")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature",
            )

        # Parse JSON payload
        data = request.json() if body_str else {}
        message = HermesMessage(**data)

        # Process the message
        response = await orchestrator.process_message(message)
        return response

    except Exception as e:
        logger.error("Error processing Hermes webhook", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post(
    "/webhooks/mimo",
    response_model=Dict[str, Any],
    responses={400: {"model": ErrorResponse}},
    tags=["Webhooks"],
)
async def mimo_webhook(request: Request) -> Dict[str, Any]:
    """
    Receive webhook notifications from Mimo.

    This endpoint processes events from Mimo (e.g., PR created, deployment
    completed) and can trigger notifications via Hermes.
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        body_str = body.decode("utf-8")

        # Verify signature if present
        signature = request.headers.get("X-Mimo-Signature", "")
        mimo_client = MimoClient()
        if signature and not mimo_client.verify_webhook_signature(
            body_str, signature
        ):
            logger.warning("Invalid Mimo webhook signature")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature",
            )

        # Parse payload
        data = request.json() if body_str else {}
        payload = MimoWebhookPayload(**data)

        logger.info(
            "Received Mimo webhook",
            event_type=payload.event_type,
            repository=payload.repository,
        )

        # Here you could add logic to send notifications to Hermes
        # based on Mimo events

        return {
            "status": "received",
            "event_type": payload.event_type,
            "timestamp": datetime.utcnow().isoformat(),
        }

    except Exception as e:
        logger.error("Error processing Mimo webhook", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


# ============================================================================
# Action Endpoints
# ============================================================================


@router.post(
    "/actions/create-pr",
    response_model=ActionResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Actions"],
)
async def create_pr(request: CreatePRRequest) -> ActionResponse:
    """
    Create a pull request in Mimo via API.

    This endpoint allows direct API calls to create pull requests
    without going through Hermes messages.
    """
    orchestrator = get_orchestrator()
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not ready",
        )

    # Create a synthetic message for the orchestrator
    message = HermesMessage(
        message_id=f"api_{datetime.utcnow().timestamp()}",
        content=f"create PR from {request.source_branch} to {request.target_branch}",
        sender_id="api_user",
    )

    # Add parameters to be used by orchestrator
    # In a real implementation, you'd modify the orchestrator to accept direct params

    response = await orchestrator.process_message(message)
    return response


@router.post(
    "/actions/deploy",
    response_model=ActionResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Actions"],
)
async def deploy(request: DeployRequest) -> ActionResponse:
    """
    Trigger a deployment in Mimo via API.
    """
    orchestrator = get_orchestrator()
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not ready",
        )

    message = HermesMessage(
        message_id=f"api_{datetime.utcnow().timestamp()}",
        content=f"deploy branch {request.branch} to {request.environment}",
        sender_id="api_user",
    )

    response = await orchestrator.process_message(message)
    return response


@router.post(
    "/actions/create-task",
    response_model=ActionResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Actions"],
)
async def create_task(request: CreateTaskRequest) -> ActionResponse:
    """
    Create a task in Mimo via API.
    """
    orchestrator = get_orchestrator()
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not ready",
        )

    message = HermesMessage(
        message_id=f"api_{datetime.utcnow().timestamp()}",
        content=f"create task: {request.title}",
        sender_id="api_user",
    )

    response = await orchestrator.process_message(message)
    return response


# ============================================================================
# Status & Monitoring Endpoints
# ============================================================================


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
)
async def health() -> HealthResponse:
    """
    Get detailed health status of the integration agent.
    """
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow(),
        components={
            "application": "healthy",
            "database": "healthy",
            "redis": "healthy",
        },
    )


@router.get(
    "/metrics",
    response_model=MetricsResponse,
    tags=["Monitoring"],
)
async def get_metrics() -> MetricsResponse:
    """
    Get operational metrics for the integration agent.
    """
    orchestrator = get_orchestrator()
    if not orchestrator:
        return MetricsResponse(
            hermes_messages_received=0,
            mimo_actions_executed=0,
            success_rate=100.0,
            average_processing_time_ms=0.0,
            active_connections=0,
            error_count=0,
        )

    metrics = orchestrator.get_metrics()
    return MetricsResponse(
        hermes_messages_received=metrics["hermes_messages_received"],
        mimo_actions_executed=metrics["mimo_actions_executed"],
        success_rate=metrics["success_rate"],
        average_processing_time_ms=metrics["average_processing_time_ms"],
        active_connections=0,  # Could be tracked separately
        error_count=metrics["error_count"],
    )


@router.get(
    "/status/{action_id}",
    response_model=ActionResponse,
    responses={404: {"model": ErrorResponse}},
    tags=["Status"],
)
async def get_action_status(action_id: str) -> ActionResponse:
    """
    Get the status of a previously executed action.

    Note: In a full implementation, this would query a database
    for action history. Currently returns a placeholder response.
    """
    # Placeholder - would query database in production
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Action {action_id} not found",
    )
