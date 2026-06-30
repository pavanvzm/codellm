"""
Workflow orchestrator for the Hermes-Mimo Integration Agent.

This module orchestrates the flow of messages from Hermes to actions in Mimo,
handling routing rules, validation, and execution.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.core.config import get_settings
from src.core.logging_config import get_logger
from src.integrations.hermes.client import HermesClient
from src.integrations.mimo.client import MimoClient
from src.models.schemas import (
    ActionType,
    ActionResponse,
    ActionStatus,
    HermesMessage,
    ParsedCommand,
    WorkflowRule,
)
from src.services.command_parser import CommandParser

logger = get_logger(__name__)


class WorkflowOrchestrator:
    """
    Orchestrates workflows between Hermes and Mimo.

    Features:
    - Message parsing and intent detection
    - Configurable routing rules
    - Action validation before execution
    - Retry handling with exponential backoff
    - Activity logging and audit trail
    """

    def __init__(
        self,
        hermes_client: Optional[HermesClient] = None,
        mimo_client: Optional[MimoClient] = None,
        command_parser: Optional[CommandParser] = None,
    ):
        """
        Initialize the workflow orchestrator.

        Args:
            hermes_client: Hermes API client instance.
            mimo_client: Mimo API client instance.
            command_parser: Command parser instance.
        """
        self.hermes_client = hermes_client or HermesClient()
        self.mimo_client = mimo_client or MimoClient()
        self.command_parser = command_parser or CommandParser()
        self.settings = get_settings()

        # Default routing rules
        self.routing_rules: List[WorkflowRule] = self._load_default_rules()

        # Metrics tracking
        self.metrics = {
            "messages_received": 0,
            "actions_executed": 0,
            "success_count": 0,
            "failure_count": 0,
            "processing_times": [],
        }

    def _load_default_rules(self) -> List[WorkflowRule]:
        """Load default routing rules."""
        return [
            WorkflowRule(
                rule_id="rule_001",
                name="PR Creation",
                condition="intent == 'create_pr'",
                action=ActionType.CREATE_PR,
                enabled=True,
                priority=10,
            ),
            WorkflowRule(
                rule_id="rule_002",
                name="Deployment",
                condition="intent == 'deploy'",
                action=ActionType.DEPLOY,
                enabled=True,
                priority=10,
            ),
            WorkflowRule(
                rule_id="rule_003",
                name="Task Creation",
                condition="intent == 'create_task'",
                action=ActionType.CREATE_TASK,
                enabled=True,
                priority=10,
            ),
        ]

    async def process_message(
        self, message: HermesMessage
    ) -> ActionResponse:
        """
        Process an incoming Hermes message and execute corresponding Mimo action.

        Args:
            message: The Hermes message to process.

        Returns:
            ActionResponse with execution result.
        """
        start_time = datetime.utcnow()
        self.metrics["messages_received"] += 1

        action_id = str(uuid4())
        logger.info(
            "Processing message",
            action_id=action_id,
            message_id=message.message_id,
            content=message.content[:50],
        )

        try:
            # Parse the command
            parsed_command = self.command_parser.parse(message.content)

            if parsed_command.intent == ActionType.UNKNOWN:
                return ActionResponse(
                    action_id=action_id,
                    action_type=ActionType.UNKNOWN,
                    status=ActionStatus.FAILED,
                    message="Could not understand the command. Please rephrase.",
                    error="Unknown command intent",
                )

            # Check confidence threshold
            if parsed_command.confidence < 0.6:
                logger.warning(
                    "Low confidence command",
                    action_id=action_id,
                    confidence=parsed_command.confidence,
                )
                return ActionResponse(
                    action_id=action_id,
                    action_type=parsed_command.intent,
                    status=ActionStatus.FAILED,
                    message=f"Command unclear (confidence: {parsed_command.confidence:.2f}). Please be more specific.",
                    error="Low confidence score",
                )

            # Validate and execute the action
            response = await self._execute_action(
                action_id=action_id,
                intent=parsed_command.intent,
                parameters=parsed_command.parameters,
            )

            # Update metrics
            processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            self.metrics["processing_times"].append(processing_time)
            if len(self.metrics["processing_times"]) > 1000:
                self.metrics["processing_times"] = self.metrics["processing_times"][-1000:]

            if response.status == ActionStatus.SUCCESS:
                self.metrics["success_count"] += 1
            else:
                self.metrics["failure_count"] += 1

            return response

        except Exception as e:
            logger.error(
                "Error processing message",
                action_id=action_id,
                error=str(e),
                exc_info=True,
            )
            self.metrics["failure_count"] += 1

            return ActionResponse(
                action_id=action_id,
                action_type=ActionType.UNKNOWN,
                status=ActionStatus.FAILED,
                message="An error occurred while processing your request.",
                error=str(e),
            )

    async def _execute_action(
        self,
        action_id: str,
        intent: ActionType,
        parameters: Dict[str, Any],
    ) -> ActionResponse:
        """
        Execute a Mimo action based on parsed intent.

        Args:
            action_id: Unique action identifier.
            intent: Detected action type.
            parameters: Extracted parameters for the action.

        Returns:
            ActionResponse with execution result.
        """
        self.metrics["actions_executed"] += 1

        try:
            if intent == ActionType.CREATE_PR:
                return await self._create_pull_request(action_id, parameters)
            elif intent == ActionType.DEPLOY:
                return await self._trigger_deployment(action_id, parameters)
            elif intent == ActionType.CREATE_TASK:
                return await self._create_task(action_id, parameters)
            elif intent == ActionType.STATUS_CHECK:
                return await self._check_status(action_id, parameters)
            elif intent == ActionType.MERGE:
                return await self._merge_pr(action_id, parameters)
            else:
                return ActionResponse(
                    action_id=action_id,
                    action_type=intent,
                    status=ActionStatus.FAILED,
                    message=f"Unsupported action type: {intent}",
                    error="Unsupported action",
                )

        except Exception as e:
            logger.error(
                "Action execution failed",
                action_id=action_id,
                intent=intent,
                error=str(e),
            )
            return ActionResponse(
                action_id=action_id,
                action_type=intent,
                status=ActionStatus.FAILED,
                message="Action execution failed.",
                error=str(e),
            )

    async def _create_pull_request(
        self, action_id: str, parameters: Dict[str, Any]
    ) -> ActionResponse:
        """Create a pull request in Mimo."""
        source_branch = parameters.get("source_branch")
        target_branch = parameters.get("target_branch")
        title = parameters.get("title", f"PR from {source_branch}")

        if not source_branch or not target_branch:
            return ActionResponse(
                action_id=action_id,
                action_type=ActionType.CREATE_PR,
                status=ActionStatus.FAILED,
                message="Missing required parameters: source_branch and target_branch",
                error="Missing parameters",
            )

        result = await self.mimo_client.create_pull_request(
            repository="default-repo",  # Could be configurable
            source_branch=source_branch,
            target_branch=target_branch,
            title=title,
            description=parameters.get("description", ""),
            reviewers=parameters.get("reviewers"),
            labels=parameters.get("labels"),
        )

        return ActionResponse(
            action_id=action_id,
            action_type=ActionType.CREATE_PR,
            status=ActionStatus.SUCCESS,
            message=f"Pull request created successfully: {result.get('pr_id')}",
            result={"pr_id": result.get("pr_id"), "url": result.get("url")},
        )

    async def _trigger_deployment(
        self, action_id: str, parameters: Dict[str, Any]
    ) -> ActionResponse:
        """Trigger a deployment in Mimo."""
        branch = parameters.get("branch")
        environment = parameters.get("environment", "staging")

        if not branch:
            return ActionResponse(
                action_id=action_id,
                action_type=ActionType.DEPLOY,
                status=ActionStatus.FAILED,
                message="Missing required parameter: branch",
                error="Missing parameters",
            )

        result = await self.mimo_client.trigger_deployment(
            repository="default-repo",
            branch=branch,
            environment=environment,
            skip_tests=parameters.get("skip_tests", False),
        )

        return ActionResponse(
            action_id=action_id,
            action_type=ActionType.DEPLOY,
            status=ActionStatus.SUCCESS,
            message=f"Deployment triggered: {result.get('deployment_id')}",
            result={
                "deployment_id": result.get("deployment_id"),
                "environment": environment,
            },
        )

    async def _create_task(
        self, action_id: str, parameters: Dict[str, Any]
    ) -> ActionResponse:
        """Create a task in Mimo."""
        title = parameters.get("title")

        if not title:
            return ActionResponse(
                action_id=action_id,
                action_type=ActionType.CREATE_TASK,
                status=ActionStatus.FAILED,
                message="Missing required parameter: title",
                error="Missing parameters",
            )

        result = await self.mimo_client.create_task(
            repository="default-repo",
            title=title,
            description=parameters.get("description", ""),
            assignee=parameters.get("assignee"),
            priority=parameters.get("priority", "medium"),
            labels=parameters.get("labels"),
        )

        return ActionResponse(
            action_id=action_id,
            action_type=ActionType.CREATE_TASK,
            status=ActionStatus.SUCCESS,
            message=f"Task created: {result.get('task_id')}",
            result={"task_id": result.get("task_id")},
        )

    async def _check_status(
        self, action_id: str, parameters: Dict[str, Any]
    ) -> ActionResponse:
        """Check status of a PR or branch."""
        identifier = parameters.get("identifier")

        if not identifier:
            return ActionResponse(
                action_id=action_id,
                action_type=ActionType.STATUS_CHECK,
                status=ActionStatus.FAILED,
                message="Missing required parameter: identifier",
                error="Missing parameters",
            )

        result = await self.mimo_client.get_repository_status(
            repository="default-repo",
            branch=identifier if parameters.get("type") == "branch" else None,
        )

        return ActionResponse(
            action_id=action_id,
            action_type=ActionType.STATUS_CHECK,
            status=ActionStatus.SUCCESS,
            message="Status retrieved successfully",
            result=result,
        )

    async def _merge_pr(
        self, action_id: str, parameters: Dict[str, Any]
    ) -> ActionResponse:
        """Merge a pull request in Mimo."""
        pr_id = parameters.get("pr_id")

        if not pr_id:
            return ActionResponse(
                action_id=action_id,
                action_type=ActionType.MERGE,
                status=ActionStatus.FAILED,
                message="Missing required parameter: pr_id",
                error="Missing parameters",
            )

        result = await self.mimo_client.merge_pull_request(
            repository="default-repo",
            pr_id=pr_id,
            merge_method=parameters.get("merge_method", "merge"),
        )

        return ActionResponse(
            action_id=action_id,
            action_type=ActionType.MERGE,
            status=ActionStatus.SUCCESS,
            message="Pull request merged successfully",
            result=result,
        )

    def get_metrics(self) -> Dict[str, Any]:
        """Get current orchestrator metrics."""
        avg_processing_time = (
            sum(self.metrics["processing_times"]) / len(self.metrics["processing_times"])
            if self.metrics["processing_times"]
            else 0.0
        )

        total_actions = self.metrics["success_count"] + self.metrics["failure_count"]
        success_rate = (
            (self.metrics["success_count"] / total_actions * 100)
            if total_actions > 0
            else 100.0
        )

        return {
            "hermes_messages_received": self.metrics["messages_received"],
            "mimo_actions_executed": self.metrics["actions_executed"],
            "success_rate": round(success_rate, 2),
            "average_processing_time_ms": round(avg_processing_time, 2),
            "error_count": self.metrics["failure_count"],
        }

    async def cleanup(self) -> None:
        """Clean up client connections."""
        await self.hermes_client.close()
        await self.mimo_client.close()
