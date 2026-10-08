"""
AIQA Test Synthesis & Portfolio Architecture Package (Phase 12E).
Exposes the core abstractions for behavioral test portfolios,
synthesis, optimization, strengthening, reconciliation, and bounded execution.
"""

from aiqa.src.synthesis.models import (
    BehavioralTest,
    BehavioralTestPortfolio,
    BehavioralTestStatus,
    TestFamily,
    TestExecutionVerdict,
    TestSynthesisBudget,
    PortfolioHealthMetrics,
    BehavioralCoverageMatrixEntry,
)
from aiqa.src.synthesis.optimizer import TestSetOptimizer, ClusterSummary
from aiqa.src.synthesis.strengthener import TestStrengthener
from aiqa.src.synthesis.reconciler import PortfolioReconciler, EvolutionClassification, ReconciliationAction
from aiqa.src.synthesis.state_machine import BehavioralStateMachine, BehavioralStateNode, BehavioralTransitionEdge
from aiqa.src.synthesis.synthesizer import BehavioralTestSynthesizer
from aiqa.src.synthesis.portfolio_executor import (
    PortfolioExecutor,
    PreconditionFailureError,
    CapabilityDriftError,
)

__all__ = [
    "BehavioralTest",
    "BehavioralTestPortfolio",
    "BehavioralTestStatus",
    "TestFamily",
    "TestExecutionVerdict",
    "TestSynthesisBudget",
    "PortfolioHealthMetrics",
    "BehavioralCoverageMatrixEntry",
    "TestSetOptimizer",
    "ClusterSummary",
    "TestStrengthener",
    "PortfolioReconciler",
    "EvolutionClassification",
    "ReconciliationAction",
    "BehavioralStateMachine",
    "BehavioralStateNode",
    "BehavioralTransitionEdge",
    "BehavioralTestSynthesizer",
    "PortfolioExecutor",
    "PreconditionFailureError",
    "CapabilityDriftError",
]
