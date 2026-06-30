"""
Mimo integration package for the Hermes-Mimo Integration Agent.

This package provides client and utilities for interacting with
the Mimo code management platform.
"""

from src.integrations.mimo.client import MimoClient, MimoClientError

__all__ = ["MimoClient", "MimoClientError"]
