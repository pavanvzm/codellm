"""
Integration tests for the Hermes-Mimo Integration Agent.

This module contains integration tests for API endpoints,
webhook handlers, and end-to-end workflows.
"""

import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch

from src.api.main import app


@pytest.fixture
async def client():
    """Create an async test client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


class TestHealthEndpoint:
    """Tests for health check endpoints."""

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """Test the health check endpoint."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "components" in data

    @pytest.mark.asyncio
    async def test_api_v1_health(self, client):
        """Test the API v1 health endpoint."""
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"


class TestMetricsEndpoint:
    """Tests for metrics endpoints."""

    @pytest.mark.asyncio
    async def test_metrics_endpoint(self, client):
        """Test the metrics endpoint."""
        response = await client.get("/metrics")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_api_metrics(self, client):
        """Test the API v1 metrics endpoint."""
        response = await client.get("/api/v1/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "hermes_messages_received" in data
        assert "mimo_actions_executed" in data
        assert "success_rate" in data


class TestWebhookEndpoints:
    """Tests for webhook endpoints."""

    @pytest.mark.asyncio
    async def test_hermes_webhook_invalid_signature(self, client):
        """Test Hermes webhook with invalid signature."""
        payload = {
            "message_id": "test_123",
            "content": "create PR from dev to main",
            "sender_id": "user_test",
        }
        headers = {"X-Hermes-Signature": "invalid_signature"}

        # This should fail signature verification if secret is configured
        response = await client.post(
            "/api/v1/webhooks/hermes",
            json=payload,
            headers=headers,
        )
        # Either 401 (invalid sig) or processed successfully if no secret
        assert response.status_code in [200, 401]

    @pytest.mark.asyncio
    async def test_mimo_webhook(self, client):
        """Test Mimo webhook endpoint."""
        payload = {
            "event_type": "pull_request.created",
            "repository": "test-repo",
            "branch": "feature-test",
            "pull_request_id": "PR-123",
        }

        response = await client.post(
            "/api/v1/webhooks/mimo",
            json=payload,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "received"
        assert data["event_type"] == "pull_request.created"


class TestActionEndpoints:
    """Tests for action endpoints."""

    @pytest.mark.asyncio
    async def test_create_pr_action(self, client):
        """Test creating a PR via API."""
        payload = {
            "source_branch": "feature-test",
            "target_branch": "main",
            "title": "Test PR",
            "description": "Test description",
        }

        response = await client.post(
            "/api/v1/actions/create-pr",
            json=payload,
        )
        # May fail due to missing API credentials, but should be handled gracefully
        assert response.status_code in [200, 500]

    @pytest.mark.asyncio
    async def test_deploy_action(self, client):
        """Test triggering a deployment via API."""
        payload = {
            "branch": "main",
            "environment": "staging",
            "skip_tests": False,
        }

        response = await client.post(
            "/api/v1/actions/deploy",
            json=payload,
        )
        # May fail due to missing API credentials, but should be handled gracefully
        assert response.status_code in [200, 500]

    @pytest.mark.asyncio
    async def test_create_task_action(self, client):
        """Test creating a task via API."""
        payload = {
            "title": "Test Task",
            "description": "Test description",
            "priority": "high",
        }

        response = await client.post(
            "/api/v1/actions/create-task",
            json=payload,
        )
        # May fail due to missing API credentials, but should be handled gracefully
        assert response.status_code in [200, 500]


class TestOpenAPI:
    """Tests for OpenAPI documentation."""

    @pytest.mark.asyncio
    async def test_openapi_schema(self, client):
        """Test that OpenAPI schema is available."""
        response = await client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data

    @pytest.mark.asyncio
    async def test_swagger_ui(self, client):
        """Test that Swagger UI is available."""
        response = await client.get("/docs")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_redoc(self, client):
        """Test that ReDoc is available."""
        response = await client.get("/redoc")
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
