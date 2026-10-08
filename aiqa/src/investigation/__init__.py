"""
Phase 12D: Autonomous Regression Investigation & Change Attribution.
"""

from aiqa.src.investigation.models import (
    ChangeSourceCategory,
    AttributionLevel,
    HypothesisStatus,
    HypothesisSource,
    InvestigationState,
    GitAvailability,
    RegressionBoundary,
    ChangeEvidenceItem,
    RootCauseHypothesis,
    InvestigationObjective,
    InvestigationBudget,
    AttributionRecord,
    InvestigationMetrics,
)
from aiqa.src.investigation.boundary_resolver import RegressionBoundaryResolver
from aiqa.src.investigation.change_collector import ChangeEvidenceCollector
from aiqa.src.investigation.hypothesis_engine import HypothesisCompiler, HypothesisGenerator
from aiqa.src.investigation.planner import InvestigationPlanner
from aiqa.src.investigation.evaluator import HypothesisEvaluator
from aiqa.src.investigation.attribution_engine import AttributionEngine
from aiqa.src.investigation.investigation_coordinator import AutonomousInvestigationCoordinator

__all__ = [
    "ChangeSourceCategory",
    "AttributionLevel",
    "HypothesisStatus",
    "HypothesisSource",
    "InvestigationState",
    "GitAvailability",
    "RegressionBoundary",
    "ChangeEvidenceItem",
    "RootCauseHypothesis",
    "InvestigationObjective",
    "InvestigationBudget",
    "AttributionRecord",
    "InvestigationMetrics",
    "RegressionBoundaryResolver",
    "ChangeEvidenceCollector",
    "HypothesisCompiler",
    "HypothesisGenerator",
    "InvestigationPlanner",
    "HypothesisEvaluator",
    "AttributionEngine",
    "AutonomousInvestigationCoordinator",
]
