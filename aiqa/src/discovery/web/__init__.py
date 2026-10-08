"""
Web Application Discovery & UI Workflow Package for AIQA.
"""

from aiqa.src.discovery.web.models import (
    WebPage, NavigationTransition, UIWorkflow, UIWorkflowStep, UICheckpoint, ApplicationModel
)
from aiqa.src.discovery.web.browser_session import BrowserSession
from aiqa.src.discovery.web.discovery_service import WebDiscoveryService, ReadOnlyDiscoveryPolicyError

__all__ = [
    "WebPage",
    "NavigationTransition",
    "UIWorkflow",
    "UIWorkflowStep",
    "UICheckpoint",
    "ApplicationModel",
    "BrowserSession",
    "WebDiscoveryService",
    "ReadOnlyDiscoveryPolicyError"
]
