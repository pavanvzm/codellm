"""
Natural Language Command Parser for the Hermes-Mimo Integration Agent.

This module parses natural language commands from Hermes messages
and converts them into actionable Mimo operations.
"""

import re
from typing import Any, Dict, Optional, Tuple

from src.core.logging_config import get_logger
from src.models.schemas import ActionType, ParsedCommand

logger = get_logger(__name__)


class CommandParser:
    """
    Parser for natural language commands.

    Supports various command patterns for interacting with Mimo
    through Hermes messages.
    """

    # Command patterns with regex
    PATTERNS = {
        "create_pr": [
            r"(?:create|open|make)\s+(?:a\s+)?(?:pr|pull\s*request)\s+(?:from\s+)?(\S+)\s+(?:to|into|→)\s+(\S+)",
            r"(?:create|open|make)\s+(?:a\s+)?pr\s+(?:with\s+)?(\S+)\s+(?:against|targeting)\s+(\S+)",
        ],
        "deploy": [
            r"(?:deploy|release|push)\s+(?:branch\s+)?(\S+)\s+(?:to\s+)?(?:env(?:ironment)?\s+)?(\S+)",
            r"(?:deploy|release)\s+(?:the\s+)?(\S+)\s+(?:branch\s+)?(?:to\s+)?(\S+)",
        ],
        "create_task": [
            r"(?:create|add|make)\s+(?:a\s+)?(?:task|ticket|issue)\s*(?::\s*)?(.+)",
            r"(?:task|ticket)\s*(?::\s*)?(.+)",
        ],
        "status_check": [
            r"(?:what'?s?\s+the?\s+)?(?:status|state)\s+(?:of\s+)?(?:pr[-\s]?)?(\S+)",
            r"(?:check|get)\s+(?:the\s+)?(?:status|state)\s+(?:of\s+)?(\S+)",
        ],
        "merge": [
            r"(?:merge|accept)\s+(?:pr[-\s]?)?(\S+)",
            r"(?:merge|accept)\s+(?:the\s+)?(?:pull\s*request\s+)?(\S+)",
        ],
    }

    # Keywords that indicate specific parameters
    ENVIRONMENT_KEYWORDS = {
        "staging": "staging",
        "stage": "staging",
        "prod": "production",
        "production": "production",
        "live": "production",
        "dev": "development",
        "development": "development",
        "test": "testing",
        "testing": "testing",
    }

    PRIORITY_KEYWORDS = {
        "urgent": "high",
        "high": "high",
        "medium": "medium",
        "normal": "medium",
        "low": "low",
    }

    def parse(self, message_content: str) -> ParsedCommand:
        """
        Parse a natural language message into a structured command.

        Args:
            message_content: The message text to parse.

        Returns:
            ParsedCommand with detected intent and parameters.
        """
        content = message_content.strip().lower()

        # Try each pattern category
        for action_type, patterns in self.PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    groups = match.groups()
                    parameters = self._extract_parameters(
                        action_type, groups, content
                    )
                    confidence = self._calculate_confidence(match, content)

                    logger.info(
                        "Command parsed",
                        action_type=action_type,
                        confidence=confidence,
                        parameters=parameters,
                    )

                    return ParsedCommand(
                        intent=ActionType(action_type),
                        confidence=confidence,
                        parameters=parameters,
                        original_message=message_content,
                    )

        # No pattern matched
        logger.debug("No command pattern matched", content=content)
        return ParsedCommand(
            intent=ActionType.UNKNOWN,
            confidence=0.0,
            parameters={"unparsed_content": message_content},
            original_message=message_content,
        )

    def _extract_parameters(
        self, action_type: str, groups: Tuple[str, ...], full_content: str
    ) -> Dict[str, Any]:
        """
        Extract structured parameters from regex match groups.

        Args:
            action_type: The detected action type.
            groups: Regex match groups.
            full_content: Full message content for additional context.

        Returns:
            Dictionary of extracted parameters.
        """
        params: Dict[str, Any] = {}

        if action_type == "create_pr":
            if len(groups) >= 2:
                params["source_branch"] = self._clean_branch_name(groups[0])
                params["target_branch"] = self._clean_branch_name(groups[1])
            params["title"] = self._generate_pr_title(full_content)

        elif action_type == "deploy":
            if len(groups) >= 2:
                params["branch"] = self._clean_branch_name(groups[0])
                env_keyword = groups[1].lower()
                params["environment"] = self.ENVIRONMENT_KEYWORDS.get(
                    env_keyword, env_keyword
                )
            params["skip_tests"] = "skip tests" in full_content.lower()

        elif action_type == "create_task":
            if groups and groups[0]:
                task_text = groups[0].strip()
                params["title"] = self._extract_task_title(task_text)
                params["description"] = self._extract_task_description(task_text)
                params["priority"] = self._detect_priority(full_content)

        elif action_type == "status_check":
            if groups and groups[0]:
                params["identifier"] = groups[0].strip()
                # Check if it's a PR or branch
                if "pr" in groups[0].lower() or "pull" in full_content.lower():
                    params["type"] = "pull_request"
                else:
                    params["type"] = "branch"

        elif action_type == "merge":
            if groups and groups[0]:
                params["pr_id"] = groups[0].strip()
                # Check for merge method
                if "squash" in full_content.lower():
                    params["merge_method"] = "squash"
                elif "rebase" in full_content.lower():
                    params["merge_method"] = "rebase"
                else:
                    params["merge_method"] = "merge"

        return params

    def _clean_branch_name(self, name: str) -> str:
        """Clean and normalize branch names."""
        # Remove common prefixes/suffixes
        name = name.strip().lower()
        name = re.sub(r"^branch\s+", "", name)
        name = re.sub(r"\s+$", "", name)
        return name

    def _generate_pr_title(self, content: str) -> str:
        """Generate a PR title from the message content."""
        # Simple heuristic: capitalize first letter of significant words
        words = content.split()
        if len(words) <= 6:
            return content.title()
        return f"PR from {content}"[:100]

    def _extract_task_title(self, text: str) -> str:
        """Extract task title from task description text."""
        # Take first part before any comma or colon, up to 50 chars
        title = re.split(r"[,:]", text)[0].strip()
        return title[:50] if title else text[:50]

    def _extract_task_description(self, text: str) -> str:
        """Extract task description from task text."""
        # Everything after the first comma/colon, or full text
        parts = re.split(r"[,:]", text, maxsplit=1)
        return parts[1].strip() if len(parts) > 1 else ""

    def _detect_priority(self, content: str) -> str:
        """Detect priority level from message content."""
        content_lower = content.lower()
        for keyword, priority in self.PRIORITY_KEYWORDS.items():
            if keyword in content_lower:
                return priority
        return "medium"

    def _calculate_confidence(
        self, match: re.Match, content: str
    ) -> float:
        """
        Calculate confidence score for the parsed command.

        Args:
            match: Regex match object.
            content: Full message content.

        Returns:
            Confidence score between 0.0 and 1.0.
        """
        # Base confidence from match quality
        base_confidence = 0.8

        # Boost if match covers most of the content
        match_ratio = (match.end() - match.start()) / len(content)
        if match_ratio > 0.8:
            base_confidence += 0.15
        elif match_ratio > 0.5:
            base_confidence += 0.1

        # Reduce confidence for very short messages
        if len(content.split()) < 3:
            base_confidence -= 0.1

        return min(max(base_confidence, 0.0), 1.0)
