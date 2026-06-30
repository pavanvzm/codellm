"""
Unit tests for the Hermes-Mimo Integration Agent.

This module contains unit tests for core functionality including
command parsing, API clients, and workflow orchestration.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.models.schemas import (
    ActionType,
    ActionStatus,
    HermesMessage,
    ParsedCommand,
)
from src.services.command_parser import CommandParser


class TestCommandParser:
    """Tests for the CommandParser class."""

    @pytest.fixture
    def parser(self):
        """Create a command parser instance."""
        return CommandParser()

    def test_parse_create_pr_command(self, parser):
        """Test parsing a create PR command."""
        message = "create PR from feature-login to main"
        result = parser.parse(message)

        assert result.intent == ActionType.CREATE_PR
        assert result.confidence > 0.5
        assert result.parameters.get("source_branch") == "feature-login"
        assert result.parameters.get("target_branch") == "main"

    def test_parse_deploy_command(self, parser):
        """Test parsing a deploy command."""
        message = "deploy branch feature-auth to staging"
        result = parser.parse(message)

        assert result.intent == ActionType.DEPLOY
        assert result.confidence > 0.5
        assert result.parameters.get("branch") == "feature-auth"
        assert result.parameters.get("environment") == "staging"

    def test_parse_create_task_command(self, parser):
        """Test parsing a create task command."""
        message = "create task: fix login bug in auth module"
        result = parser.parse(message)

        assert result.intent == ActionType.CREATE_TASK
        assert result.confidence > 0.5
        assert "title" in result.parameters

    def test_parse_status_check_command(self, parser):
        """Test parsing a status check command."""
        message = "status of PR-123"
        result = parser.parse(message)

        assert result.intent == ActionType.STATUS_CHECK
        assert result.confidence > 0.5
        assert result.parameters.get("identifier") == "PR-123"

    def test_parse_merge_command(self, parser):
        """Test parsing a merge command."""
        message = "merge PR-456 with squash"
        result = parser.parse(message)

        assert result.intent == ActionType.MERGE
        assert result.confidence > 0.5
        assert result.parameters.get("pr_id") == "PR-456"
        assert result.parameters.get("merge_method") == "squash"

    def test_parse_unknown_command(self, parser):
        """Test parsing an unknown command."""
        message = "this is not a valid command xyz123"
        result = parser.parse(message)

        assert result.intent == ActionType.UNKNOWN
        assert result.confidence == 0.0

    def test_parse_case_insensitive(self, parser):
        """Test that parsing is case insensitive."""
        message = "CREATE PR FROM feature-test TO main"
        result = parser.parse(message)

        assert result.intent == ActionType.CREATE_PR
        assert result.confidence > 0.5

    def test_parse_with_variations(self, parser):
        """Test parsing with different command variations."""
        variations = [
            "open a pull request from dev to prod",
            "make pr from feature to main",
            "create a PR from branch-a to branch-b",
        ]

        for message in variations:
            result = parser.parse(message)
            assert result.intent == ActionType.CREATE_PR


class TestHermesMessage:
    """Tests for the HermesMessage model."""

    def test_create_hermes_message(self):
        """Test creating a HermesMessage instance."""
        message = HermesMessage(
            message_id="msg_123",
            content="test message",
            sender_id="user_456",
        )

        assert message.message_id == "msg_123"
        assert message.content == "test message"
        assert message.sender_id == "user_456"
        assert message.channel_id is None

    def test_hermes_message_with_metadata(self):
        """Test creating a HermesMessage with metadata."""
        message = HermesMessage(
            message_id="msg_123",
            content="test message",
            sender_id="user_456",
            channel_id="channel_789",
            metadata={"thread_id": "thread_001"},
        )

        assert message.channel_id == "channel_789"
        assert message.metadata == {"thread_id": "thread_001"}


class TestParsedCommand:
    """Tests for the ParsedCommand model."""

    def test_create_parsed_command(self):
        """Test creating a ParsedCommand instance."""
        command = ParsedCommand(
            intent=ActionType.CREATE_PR,
            confidence=0.95,
            parameters={"source": "dev", "target": "main"},
            original_message="create PR from dev to main",
        )

        assert command.intent == ActionType.CREATE_PR
        assert command.confidence == 0.95
        assert len(command.parameters) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
