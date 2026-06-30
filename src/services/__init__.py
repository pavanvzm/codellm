"""
Services package for the Hermes-Mimo Integration Agent.

This package contains business logic services including command parsing,
workflow orchestration, and action execution.
"""

from src.services.command_parser import CommandParser

__all__ = ["CommandParser"]
