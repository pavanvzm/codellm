"""
Mimo API client for the Hermes-Mimo Integration Agent.

This module provides a client for interacting with the Mimo code management API,
handling repository operations, pull requests, deployments, and task management.
"""

from typing import Any, Dict, List, Optional

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.core.config import get_settings
from src.core.logging_config import get_logger

logger = get_logger(__name__)


class MimoClientError(Exception):
    """Exception raised for Mimo API errors."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class MimoClient:
    """
    Client for interacting with the Mimo code management API.

    Features:
    - OAuth 2.0 / Token-based authentication
    - Automatic retry with exponential backoff
    - Repository and PR management
    - Deployment triggering
    - Task creation and management
    """

    def __init__(self, api_url: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize the Mimo client.

        Args:
            api_url: Mimo API base URL. Uses config if not provided.
            api_key: Mimo API key. Uses config if not provided.
        """
        settings = get_settings()
        self.api_url = api_url or settings.mimo_api_url
        self.api_key = api_key or settings.mimo_api_key
        self.webhook_secret = settings.mimo_webhook_secret

        if not self.api_key:
            logger.warning("Mimo API key not configured")

        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with proper headers."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "HermesMimoIntegration/1.0",
                },
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client connection."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def create_pull_request(
        self,
        repository: str,
        source_branch: str,
        target_branch: str,
        title: str,
        description: str = "",
        reviewers: Optional[List[str]] = None,
        labels: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Create a pull request in Mimo.

        Args:
            repository: Repository name.
            source_branch: Source branch name.
            target_branch: Target branch name.
            title: PR title.
            description: PR description.
            reviewers: List of reviewer usernames/IDs.
            labels: List of labels to apply.

        Returns:
            Response from Mimo API with PR details.

        Raises:
            MimoClientError: If the API request fails.
        """
        client = await self._get_client()

        payload = {
            "repository": repository,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "title": title,
            "description": description,
        }
        if reviewers:
            payload["reviewers"] = reviewers
        if labels:
            payload["labels"] = labels

        try:
            response = await client.post("/pull-requests", json=payload)
            response.raise_for_status()
            result = response.json()
            logger.info(
                "Pull request created in Mimo",
                repository=repository,
                pr_id=result.get("pr_id"),
                source_branch=source_branch,
                target_branch=target_branch,
            )
            return result
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to create pull request in Mimo",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise MimoClientError(
                f"Failed to create PR: {e.response.status_code}",
                status_code=e.response.status_code,
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def trigger_deployment(
        self,
        repository: str,
        branch: str,
        environment: str,
        commit_hash: Optional[str] = None,
        skip_tests: bool = False,
    ) -> Dict[str, Any]:
        """
        Trigger a deployment in Mimo.

        Args:
            repository: Repository name.
            branch: Branch to deploy.
            environment: Target environment (staging, production, etc.).
            commit_hash: Specific commit to deploy (optional).
            skip_tests: Whether to skip tests (default: False).

        Returns:
            Response from Mimo API with deployment details.

        Raises:
            MimoClientError: If the API request fails.
        """
        client = await self._get_client()

        payload = {
            "repository": repository,
            "branch": branch,
            "environment": environment,
            "skip_tests": skip_tests,
        }
        if commit_hash:
            payload["commit_hash"] = commit_hash

        try:
            response = await client.post("/deployments", json=payload)
            response.raise_for_status()
            result = response.json()
            logger.info(
                "Deployment triggered in Mimo",
                repository=repository,
                branch=branch,
                environment=environment,
                deployment_id=result.get("deployment_id"),
            )
            return result
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to trigger deployment in Mimo",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise MimoClientError(
                f"Failed to trigger deployment: {e.response.status_code}",
                status_code=e.response.status_code,
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def create_task(
        self,
        repository: str,
        title: str,
        description: str = "",
        assignee: Optional[str] = None,
        priority: str = "medium",
        due_date: Optional[str] = None,
        labels: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Create a task in Mimo.

        Args:
            repository: Repository name.
            title: Task title.
            description: Task description.
            assignee: User to assign the task to.
            priority: Task priority (low, medium, high).
            due_date: Due date in ISO format.
            labels: List of labels to apply.

        Returns:
            Response from Mimo API with task details.

        Raises:
            MimoClientError: If the API request fails.
        """
        client = await self._get_client()

        payload = {
            "repository": repository,
            "title": title,
            "description": description,
            "priority": priority,
        }
        if assignee:
            payload["assignee"] = assignee
        if due_date:
            payload["due_date"] = due_date
        if labels:
            payload["labels"] = labels

        try:
            response = await client.post("/tasks", json=payload)
            response.raise_for_status()
            result = response.json()
            logger.info(
                "Task created in Mimo",
                repository=repository,
                task_id=result.get("task_id"),
                title=title,
            )
            return result
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to create task in Mimo",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise MimoClientError(
                f"Failed to create task: {e.response.status_code}",
                status_code=e.response.status_code,
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def get_repository_status(
        self, repository: str, branch: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get repository status from Mimo.

        Args:
            repository: Repository name.
            branch: Optional branch to check (default: default branch).

        Returns:
            Repository status information.

        Raises:
            MimoClientError: If the API request fails.
        """
        client = await self._get_client()

        params = {}
        if branch:
            params["branch"] = branch

        try:
            response = await client.get(
                f"/repositories/{repository}/status", params=params
            )
            response.raise_for_status()
            result = response.json()
            logger.info(
                "Retrieved repository status from Mimo",
                repository=repository,
                branch=branch,
            )
            return result
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to get repository status from Mimo",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise MimoClientError(
                f"Failed to get repository status: {e.response.status_code}",
                status_code=e.response.status_code,
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def merge_pull_request(
        self, repository: str, pr_id: str, merge_method: str = "merge"
    ) -> Dict[str, Any]:
        """
        Merge a pull request in Mimo.

        Args:
            repository: Repository name.
            pr_id: Pull request ID.
            merge_method: Merge method (merge, squash, rebase).

        Returns:
            Response from Mimo API with merge details.

        Raises:
            MimoClientError: If the API request fails.
        """
        client = await self._get_client()

        payload = {"merge_method": merge_method}

        try:
            response = await client.post(
                f"/repositories/{repository}/pull-requests/{pr_id}/merge",
                json=payload,
            )
            response.raise_for_status()
            result = response.json()
            logger.info(
                "Pull request merged in Mimo",
                repository=repository,
                pr_id=pr_id,
                merge_method=merge_method,
            )
            return result
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to merge pull request in Mimo",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise MimoClientError(
                f"Failed to merge PR: {e.response.status_code}",
                status_code=e.response.status_code,
            )

    def verify_webhook_signature(
        self, payload: str, signature: str
    ) -> bool:
        """
        Verify webhook signature from Mimo.

        Args:
            payload: Raw webhook payload.
            signature: Signature from webhook header.

        Returns:
            True if signature is valid, False otherwise.
        """
        import hmac
        import hashlib

        if not self.webhook_secret:
            logger.warning("Mimo webhook secret not configured")
            return False

        expected_signature = hmac.new(
            self.webhook_secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(signature, expected_signature)

    async def health_check(self) -> bool:
        """
        Check if Mimo API is accessible.

        Returns:
            True if healthy, False otherwise.
        """
        try:
            client = await self._get_client()
            response = await client.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.error("Mimo health check failed", error=str(e))
            return False
