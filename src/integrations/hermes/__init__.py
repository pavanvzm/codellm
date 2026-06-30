"""
Hermes integration package for the Hermes-Mimo Integration Agent.

This package provides client and utilities for interacting with
the Hermes messaging system.
"""

from src.integrations.hermes.client import HermesClient, HermesClientError

__all__ = ["HermesClient", "HermesClientError"]
