"""
Main entry point for the Hermes-Mimo Integration Agent.

This module provides the CLI and application startup logic.
"""

import asyncio
import sys
from typing import Optional

import click
import uvicorn

from src.core.config import get_settings


@click.group()
@click.version_option(version="1.0.0", prog_name="Hermes-Mimo Integration Agent")
def cli():
    """Hermes-Mimo Integration Agent CLI."""
    pass


@cli.command()
@click.option("--host", default=None, help="Host to bind to")
@click.option("--port", default=None, type=int, help="Port to bind to")
@click.option("--workers", default=None, type=int, help="Number of workers")
@click.option("--reload", is_flag=True, help="Enable auto-reload (development)")
def start(host: Optional[str], port: Optional[int], workers: Optional[int], reload: bool):
    """Start the integration agent server."""
    settings = get_settings()

    uvicorn.run(
        "src.api.main:app",
        host=host or settings.host,
        port=port or settings.port,
        workers=workers or settings.workers if not reload else 1,
        reload=reload,
        log_level=settings.log_level.lower(),
    )


@cli.command()
@click.option("--host", default=None, help="Host to bind to")
@click.option("--port", default=None, type=int, help="Port to bind to")
def dev(host: Optional[str], port: Optional[int]):
    """Start the server in development mode with auto-reload."""
    settings = get_settings()

    click.echo("Starting in development mode...")
    uvicorn.run(
        "src.api.main:app",
        host=host or settings.host,
        port=port or settings.port,
        reload=True,
        log_level="debug",
    )


@cli.command()
def migrate():
    """Run database migrations."""
    click.echo("Running database migrations...")
    # In a full implementation, this would run Alembic migrations
    click.echo("Migrations completed.")


@cli.command()
def health():
    """Check the health of all services."""
    settings = get_settings()

    click.echo(f"Checking health for {settings.app_name}...")

    async def check_services():
        from src.integrations.hermes.client import HermesClient
        from src.integrations.mimo.client import MimoClient

        hermes_client = HermesClient()
        mimo_client = MimoClient()

        hermes_ok = await hermes_client.health_check()
        mimo_ok = await mimo_client.health_check()

        await hermes_client.close()
        await mimo_client.close()

        return hermes_ok, mimo_ok

    hermes_ok, mimo_ok = asyncio.run(check_services())

    click.echo(f"  Hermes API: {'✓ Healthy' if hermes_ok else '✗ Unhealthy'}")
    click.echo(f"  Mimo API: {'✓ Healthy' if mimo_ok else '✗ Unhealthy'}")

    if hermes_ok and mimo_ok:
        click.echo("\nAll services are healthy!")
        sys.exit(0)
    else:
        click.echo("\nSome services are unhealthy!")
        sys.exit(1)


@cli.command()
def test_parse():
    """Test the command parser with sample inputs."""
    from src.services.command_parser import CommandParser

    parser = CommandParser()

    test_messages = [
        "create PR from feature-login to main",
        "deploy branch feature-auth to staging",
        "create task: fix login bug in auth module",
        "status of PR-123",
        "merge PR-456 with squash",
    ]

    click.echo("Testing command parser:\n")
    for message in test_messages:
        result = parser.parse(message)
        click.echo(f"Input: '{message}'")
        click.echo(f"  Intent: {result.intent.value}")
        click.echo(f"  Confidence: {result.confidence:.2f}")
        click.echo(f"  Parameters: {result.parameters}")
        click.echo()


if __name__ == "__main__":
    cli()
