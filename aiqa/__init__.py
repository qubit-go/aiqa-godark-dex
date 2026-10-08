"""
AIQA: Generative QA Engineering System.
AI generates hypotheses about how the system could fail; deterministic test executors prove or disprove them.
"""

from aiqa.src.orchestration.qa_flow import QAOrchestrator
from aiqa.src.knowledge.models import ModuleProfile, TestCase, TestExecutionResult

__version__ = "1.0.0"
__all__ = ["QAOrchestrator", "ModuleProfile", "TestCase", "TestExecutionResult"]
