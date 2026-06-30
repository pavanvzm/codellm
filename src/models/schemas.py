"""
Data models for the Hermes-Mimo Integration Agent.

This module defines Pydantic models for data validation and serialization
across the integration agent.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Supported action types for Mimo operations."""

    CREATE_PR = "create_pr"
    CREATE_TASK = "create_task"
    DEPLOY = "deploy"
    MERGE = "merge"
    STATUS_CHECK = "status_check"
    UNKNOWN = "unknown"


class MessageSource(str, Enum):
    """Source of incoming messages."""

    HERMES = "hermes"
    MIMO = "mimo"
    API = "api"
    INTERNAL = "internal"


class ActionStatus(str, Enum):
    """Status of an action execution."""

    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"


# ============================================================================
# Request Models
# ============================================================================


class HermesMessage(BaseModel):
    """Model for incoming Hermes messages."""

    message_id: str = Field(..., description="Unique message identifier")
    content: str = Field(..., description="Message content/text")
    sender_id: str = Field(..., description="ID of the message sender")
    channel_id: Optional[str] = Field(None, description="Channel/room ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "message_id": "msg_123456",
                "content": "create PR from feature-login to main",
                "sender_id": "user_789",
                "channel_id": "channel_456",
                "timestamp": "2024-01-15T10:30:00Z",
                "metadata": {"thread_id": "thread_123"},
            }
        }


class MimoWebhookPayload(BaseModel):
    """Model for incoming Mimo webhook payloads."""

    event_type: str = Field(..., description="Type of Mimo event")
    repository: str = Field(..., description="Repository name")
    branch: Optional[str] = Field(None, description="Branch name")
    pull_request_id: Optional[str] = Field(None, description="PR ID if applicable")
    commit_hash: Optional[str] = Field(None, description="Commit hash if applicable")
    status: Optional[str] = Field(None, description="Status of the event")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "pull_request.created",
                "repository": "my-project",
                "branch": "feature-new",
                "pull_request_id": "PR-123",
                "timestamp": "2024-01-15T10:30:00Z",
                "metadata": {"author": "developer@example.com"},
            }
        }


class CreatePRRequest(BaseModel):
    """Request model for creating a pull request."""

    source_branch: str = Field(..., description="Source branch name")
    target_branch: str = Field(..., description="Target branch name")
    title: str = Field(..., description="PR title")
    description: Optional[str] = Field("", description="PR description")
    reviewers: List[str] = Field(default_factory=list, description="List of reviewer IDs")
    labels: List[str] = Field(default_factory=list, description="Labels to apply")

    class Config:
        json_schema_extra = {
            "example": {
                "source_branch": "feature-login",
                "target_branch": "main",
                "title": "Add login functionality",
                "description": "Implements user login feature",
                "reviewers": ["user_123"],
                "labels": ["feature", "urgent"],
            }
        }


class DeployRequest(BaseModel):
    """Request model for deployment actions."""

    branch: str = Field(..., description="Branch to deploy")
    environment: str = Field(..., description="Target environment (e.g., staging, production)")
    commit_hash: Optional[str] = Field(None, description="Specific commit to deploy")
    skip_tests: bool = Field(False, description="Whether to skip tests")

    class Config:
        json_schema_extra = {
            "example": {
                "branch": "main",
                "environment": "staging",
                "commit_hash": "abc123",
                "skip_tests": False,
            }
        }


class CreateTaskRequest(BaseModel):
    """Request model for creating tasks."""

    title: str = Field(..., description="Task title")
    description: Optional[str] = Field("", description="Task description")
    assignee: Optional[str] = Field(None, description="User ID to assign task to")
    priority: str = Field("medium", description="Task priority (low, medium, high)")
    due_date: Optional[datetime] = Field(None, description="Task due date")
    labels: List[str] = Field(default_factory=list, description="Task labels")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Fix login bug",
                "description": "Resolve authentication issue in login module",
                "assignee": "user_456",
                "priority": "high",
                "due_date": "2024-01-20T00:00:00Z",
                "labels": ["bug", "auth"],
            }
        }


# ============================================================================
# Response Models
# ============================================================================


class ActionResponse(BaseModel):
    """Standard response model for action executions."""

    action_id: str = Field(..., description="Unique action identifier")
    action_type: ActionType = Field(..., description="Type of action performed")
    status: ActionStatus = Field(..., description="Current status of the action")
    message: str = Field(..., description="Human-readable status message")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    result: Optional[Dict[str, Any]] = Field(None, description="Action result data")
    error: Optional[str] = Field(None, description="Error message if failed")

    class Config:
        json_schema_extra = {
            "example": {
                "action_id": "action_789",
                "action_type": "create_pr",
                "status": "success",
                "message": "Pull request created successfully",
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:05Z",
                "result": {"pr_id": "PR-123", "url": "https://mimo.example.com/pr/123"},
                "error": None,
            }
        }


class HealthResponse(BaseModel):
    """Health check response model."""

    status: str = Field(..., description="Overall health status")
    version: str = Field(..., description="Application version")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    components: Dict[str, str] = Field(
        ..., description="Status of individual components"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": "2024-01-15T10:30:00Z",
                "components": {
                    "database": "healthy",
                    "redis": "healthy",
                    "hermes_api": "healthy",
                    "mimo_api": "healthy",
                },
            }
        }


class MetricsResponse(BaseModel):
    """Metrics response model for monitoring."""

    hermes_messages_received: int = Field(..., description="Total Hermes messages received")
    mimo_actions_executed: int = Field(..., description="Total Mimo actions executed")
    success_rate: float = Field(..., description="Success rate percentage")
    average_processing_time_ms: float = Field(
        ..., description="Average processing time in milliseconds"
    )
    active_connections: int = Field(..., description="Number of active connections")
    error_count: int = Field(..., description="Total error count")

    class Config:
        json_schema_extra = {
            "example": {
                "hermes_messages_received": 15234,
                "mimo_actions_executed": 8456,
                "success_rate": 99.2,
                "average_processing_time_ms": 245.5,
                "active_connections": 42,
                "error_count": 23,
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response model."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid input data",
                "details": {"field": "branch", "reason": "Branch name cannot be empty"},
                "timestamp": "2024-01-15T10:30:00Z",
            }
        }


class CommandRequest(BaseModel):
    """Request model for executing natural language commands from dashboard."""

    command: str = Field(..., description="Natural language command to execute")

    class Config:
        json_schema_extra = {
            "example": {
                "command": "deploy branch main to production"
            }
        }


# ============================================================================
# Internal Processing Models
# ============================================================================


class ParsedCommand(BaseModel):
    """Model for parsed natural language commands."""

    intent: ActionType = Field(..., description="Detected intent/action type")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Extracted parameters"
    )
    original_message: str = Field(..., description="Original message text")


class WorkflowRule(BaseModel):
    """Model for configurable routing rules."""

    rule_id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Rule name")
    condition: str = Field(..., description="Condition expression")
    action: ActionType = Field(..., description="Action to execute")
    enabled: bool = Field(True, description="Whether rule is enabled")
    priority: int = Field(0, description="Rule priority (higher = more priority)")
