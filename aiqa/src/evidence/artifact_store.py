"""
Artifact Store for AIQA.
Persists execution runs, traces, evidence, and reproduction recipes to disk.
"""

import os
import json
import time
from typing import Dict, Any, List, Optional
from aiqa.src.knowledge.models import TestExecutionResult, TestCase


class ArtifactStore:
    """Manages disk persistence of test runs, evidence, and defect reports."""

    def __init__(self, base_dir: str = "artifacts"):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)

    def save_run(
        self,
        run_id: str,
        results: List[TestExecutionResult],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Saves a batch of test execution results as JSON with execution provenance metadata."""
        run_file = os.path.join(self.base_dir, f"run_{run_id}.json")
        meta = metadata or {}
        now = time.time()
        data = {
            "run_id": run_id,
            "timestamp": now,
            "tests_planned": meta.get("tests_planned", len(results)),
            "tests_budgeted": meta.get("tests_budgeted", len(results)),
            "tests_evolved": meta.get("tests_evolved", 0),
            "total_tests": len(results),
            "tests_executed": len(results),
            "target_environment": meta.get("target_environment", "SIMULATION"),
            "execution_mode": meta.get("execution_mode", "SIMULATION"),
            "runner_type": meta.get("runner_type", "SimulationRunner"),
            "network_execution": meta.get("network_execution", False),
            "target_url": meta.get("target_url", ""),
            "metadata": meta,
            "results": [r.model_dump() for r in results]
        }
        with open(run_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)

        # Write atomic latest_run.json pointer to prevent report aggregation ambiguity
        latest_file = os.path.join(self.base_dir, "latest_run.json")
        try:
            with open(latest_file, "w", encoding="utf-8") as f:
                json.dump({
                    "latest_run_id": run_id,
                    "run_file": run_file,
                    "timestamp": now,
                    "execution_mode": data["execution_mode"],
                    "target_environment": data["target_environment"],
                    "total_tests": data["total_tests"]
                }, f, indent=2)
        except Exception:
            pass

        return run_file

    def save_defect(self, test: TestCase, result: TestExecutionResult) -> str:
        """Saves a dedicated defect reproduction file."""
        defect_dir = os.path.join(self.base_dir, "defects")
        os.makedirs(defect_dir, exist_ok=True)
        file_path = os.path.join(defect_dir, f"defect_{test.id}.md")

        content = [
            f"# Defect Report: {test.id}",
            f"**Module**: {test.module_id}",
            f"**Severity**: {result.severity}",
            f"**Category**: {test.category}",
            f"**Confidence**: {result.confidence * 100:.1f}%\n",
            f"## Hypothesis",
            f"{test.hypothesis.strip()}\n",
            f"## QA Judge Verdict",
            f"{result.judgment_reason}\n",
            f"## Reproduction Recipe",
            f"```bash",
            result.reproduction_recipe or "# No reproduction recipe available",
            f"```\n",
            f"## Execution Logs",
            "```text",
            "\n".join(str(getattr(l, "message", l)) for l in result.evidence.logs),
            "```\n"
        ]
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(content))
        return file_path
