"""
Hermes API client for the Hermes-Mimo Integration Agent.

This module provides a client for interacting with the Hermes messaging API,
handling authentication, message retrieval, and sending notifications.
"""

import asyncio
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
from src.models.schemas import HermesMessage

logger = get_logger(__name__)


class HermesClientError(Exception):
    """Exception raised for Hermes API errors."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class HermesClient:
    """
    Client for interacting with the Hermes messaging API.

    Features:
    - OAuth 2.0 / Token-based authentication
    - Automatic retry with exponential backoff
    - Connection pooling for efficiency
    - Support for webhooks and real-time messaging
    """

    def __init__(self, api_url: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize the Hermes client.

        Args:
            api_url: Hermes API base URL. Uses config if not provided.
            api_key: Hermes API key. Uses config if not provided.
        """
        settings = get_settings()
        self.api_url = api_url or settings.hermes_api_url
        self.api_key = api_key or settings.hermes_api_key
        self.webhook_secret = settings.hermes_webhook_secret

        if not self.api_key:
            logger.warning("Hermes API key not configured")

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
    async def send_message(
        self,
        channel_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Send a message to a Hermes channel.

        Args:
            channel_id: Target channel ID.
            content: Message content.
            metadata: Optional metadata to include.

        Returns:
            Response from Hermes API.

        Raises:
            HermesClientError: If the API request fails.
        """
        client = await self._get_client()

        payload = {"channel_id": channel_id, "content": content}
        if metadata:
            payload["metadata"] = metadata

        try:
            response = await client.post("/messages", json=payload)
            response.raise_for_status()
            logger.info(
                "Message sent to Hermes",
                channel_id=channel_id,
                message_id=response.json().get("message_id"),
            )
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to send message to Hermes",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise HermesClientError(
                f"Failed to send message: {e.response.status_code}",
                status_code=e.response.status_code,
            )
        except httpx.HTTPError as e:
            logger.error("HTTP error while sending message to Hermes", error=str(e))
            raise HermesClientError(f"HTTP error: {str(e)}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def get_messages(
        self,
        channel_id: Optional[str] = None,
        limit: int = 50,
        since: Optional[str] = None,
    ) -> List[HermesMessage]:
        """
        Retrieve messages from Hermes.

        Args:
            channel_id: Optional channel ID to filter messages.
            limit: Maximum number of messages to retrieve.
            since: Optional timestamp to retrieve messages since.

        Returns:
            List of HermesMessage objects.

        Raises:
            HermesClientError: If the API request fails.
        """
        client = await self._get_client()

        params = {"limit": limit}
        if channel_id:
            params["channel_id"] = channel_id
        if since:
            params["since"] = since

        try:
            response = await client.get("/messages", params=params)
            response.raise_for_status()
            data = response.json()

            messages = [
                HermesMessage(**msg) for msg in data.get("messages", [])
            ]
            logger.info(
                "Retrieved messages from Hermes",
                count=len(messages),
                channel_id=channel_id,
            )
            return messages
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to retrieve messages from Hermes",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise HermesClientError(
                f"Failed to retrieve messages: {e.response.status_code}",
                status_code=e.response.status_code,
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def send_notification(
        self,
        user_id: str,
        title: str,
        message: str,
        priority: str = "normal",
    ) -> Dict[str, Any]:
        """
        Send a notification to a Hermes user.

        Args:
            user_id: Target user ID.
            title: Notification title.
            message: Notification message.
            priority: Notification priority (low, normal, high).

        Returns:
            Response from Hermes API.

        Raises:
            HermesClientError: If the API request fails.
        """
        client = await self._get_client()

        payload = {
            "user_id": user_id,
            "title": title,
            "message": message,
            "priority": priority,
        }

        try:
            response = await client.post("/notifications", json=payload)
            response.raise_for_status()
            logger.info(
                "Notification sent via Hermes",
                user_id=user_id,
                notification_id=response.json().get("notification_id"),
            )
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(
                "Failed to send notification via Hermes",
                status_code=e.response.status_code,
                error=str(e),
            )
            raise HermesClientError(
                f"Failed to send notification: {e.response.status_code}",
                status_code=e.response.status_code,
            )

    def verify_webhook_signature(
        self, payload: str, signature: str
    ) -> bool:
        """
        Verify webhook signature from Hermes.

        Args:
            payload: Raw webhook payload.
            signature: Signature from webhook header.

        Returns:
            True if signature is valid, False otherwise.
        """
        import hmac
        import hashlib

        if not self.webhook_secret:
            logger.warning("Hermes webhook secret not configured")
            return False

        expected_signature = hmac.new(
            self.webhook_secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(signature, expected_signature)

    async def health_check(self) -> bool:
        """
        Check if Hermes API is accessible.

        Returns:
            True if healthy, False otherwise.
        """
        try:
            client = await self._get_client()
            response = await client.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.error("Hermes health check failed", error=str(e))
            return False
