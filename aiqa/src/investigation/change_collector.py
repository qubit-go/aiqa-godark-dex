"""
12D.3 / 12D.4 / 12D.13 — Change Evidence Collector & Change-Point Analysis.
Gathers deterministic change telemetry across DOM, Network, Route, Configuration,
Deployment, and Git layers, strictly distinguishing available vs. unavailable sources.
"""

from typing import Dict, List, Optional, Any, Tuple
import os
import subprocess
import time

from aiqa.src.investigation.models import (
    ChangeSourceCategory,
    ChangeEvidenceItem,
    RegressionBoundary,
    GitAvailability,
)


class ChangeEvidenceCollector:
    """
    Deterministically gathers change evidence within the regression window.
    Enforces strict truthfulness: unavailable sources are explicitly marked NOT_AVAILABLE.
    Never fabricates Git commits or deployment records.
    """

    def detect_change_window(self, boundary: RegressionBoundary) -> Tuple[int, int]:
        """Returns the temporal change window (last_known_good_cycle, first_failure_cycle]."""
        return (boundary.baseline_cycle, boundary.failure_cycle)

    def query_git_metadata(self, repo_path: Optional[str] = None) -> Tuple[GitAvailability, Dict[str, Any]]:
        """
        Safely inspects Git repository metadata if available.
        Returns (GitAvailability, metadata_dict). Never invents commits.
        """
        path = repo_path or os.getcwd()
        git_dir = os.path.join(path, ".git")

        if not os.path.exists(git_dir):
            return (GitAvailability.NOT_AVAILABLE, {"reason": "Not a Git repository"})

        try:
            # Check git status non-destructively
            res = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=3,
            )
            if res.returncode != 0:
                return (GitAvailability.NOT_AVAILABLE, {"reason": "Git command returned non-zero"})

            # Get latest commit and branch
            commit_res = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=3,
            )
            branch_res = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=3,
            )
            head_commit = commit_res.stdout.strip() if commit_res.returncode == 0 else "UNKNOWN"
            branch = branch_res.stdout.strip() if branch_res.returncode == 0 else "UNKNOWN"

            return (GitAvailability.AVAILABLE, {
                "head_commit": head_commit,
                "branch": branch,
                "repo_path": path,
            })
        except subprocess.TimeoutExpired:
            return (GitAvailability.INCONCLUSIVE, {"reason": "Git query timed out"})
        except PermissionError:
            return (GitAvailability.UNAUTHORIZED, {"reason": "Permission denied accessing Git"})
        except Exception as e:
            return (GitAvailability.NOT_AVAILABLE, {"reason": str(e)})

    def collect_changes(
        self,
        boundary: RegressionBoundary,
        known_evidence: Optional[Dict[str, Any]] = None,
        deployment_feed: Optional[List[Dict[str, Any]]] = None,
        repo_path: Optional[str] = None,
    ) -> List[ChangeEvidenceItem]:
        """
        Collects all deterministic change items corresponding to the regression boundary.
        """
        items: List[ChangeEvidenceItem] = []
        change_window = self.detect_change_window(boundary)

        # 1. DOM Changes
        if boundary.changed_elements:
            items.append(ChangeEvidenceItem(
                source_id=f"CHANGE-DOM-{boundary.capability_id}",
                category=ChangeSourceCategory.FRONTEND_BUNDLE,
                description=f"DOM element structure altered for capabilities: {', '.join(boundary.changed_elements)}",
                observed_at_cycle=boundary.failure_cycle,
                metadata={"elements": boundary.changed_elements, "surface": boundary.target_origin},
                availability="AVAILABLE",
            ))

        # 2. Network Operations Changes
        if boundary.changed_network_operations:
            items.append(ChangeEvidenceItem(
                source_id=f"CHANGE-NET-{boundary.capability_id}",
                category=ChangeSourceCategory.API_CONTRACT,
                description=f"Network endpoints diverged or returned error status: {', '.join(boundary.changed_network_operations)}",
                observed_at_cycle=boundary.failure_cycle,
                metadata={"operations": boundary.changed_network_operations},
                availability="AVAILABLE",
            ))

        # 3. Route Changes
        if boundary.changed_routes:
            items.append(ChangeEvidenceItem(
                source_id=f"CHANGE-ROUTE-{boundary.capability_id}",
                category=ChangeSourceCategory.APPLICATION_CODE,
                description=f"Route path changed to: {', '.join(boundary.changed_routes)}",
                observed_at_cycle=boundary.failure_cycle,
                metadata={"routes": boundary.changed_routes},
                availability="AVAILABLE",
            ))

        # 4. Behavioral Fields Changes
        if boundary.changed_behavioral_fields:
            category = ChangeSourceCategory.APPLICATION_CODE
            if "safety_class" in boundary.changed_behavioral_fields:
                category = ChangeSourceCategory.CONFIGURATION
            items.append(ChangeEvidenceItem(
                source_id=f"CHANGE-BEHAVIOR-{boundary.capability_id}",
                category=category,
                description=f"Behavioral fields altered: {', '.join(boundary.changed_behavioral_fields)}",
                observed_at_cycle=boundary.failure_cycle,
                metadata={"fields": boundary.changed_behavioral_fields},
                availability="AVAILABLE",
            ))

        # 5. Deployment Feed Correlation (if present)
        if deployment_feed:
            for dep in deployment_feed:
                dep_cycle = dep.get("cycle", 0)
                # Check if deployment fell into change window (last_good, first_failure]
                if change_window[0] < dep_cycle <= change_window[1]:
                    items.append(ChangeEvidenceItem(
                        source_id=f"CHANGE-DEP-{dep.get('deployment_id', 'unknown')}",
                        category=ChangeSourceCategory.DEPLOYMENT,
                        description=f"Deployment '{dep.get('deployment_id')}' occurred at cycle {dep_cycle} (version {dep.get('version', 'unknown')})",
                        observed_at_cycle=dep_cycle,
                        metadata=dep,
                        availability="AVAILABLE",
                    ))
                elif dep_cycle > change_window[1]:
                    # Deployment happened AFTER failure - Cannot be the cause!
                    items.append(ChangeEvidenceItem(
                        source_id=f"CHANGE-DEP-{dep.get('deployment_id', 'unknown')}-POST",
                        category=ChangeSourceCategory.DEPLOYMENT,
                        description=f"Deployment '{dep.get('deployment_id')}' occurred at cycle {dep_cycle} (AFTER regression cycle {change_window[1]})",
                        observed_at_cycle=dep_cycle,
                        metadata=dep,
                        availability="AVAILABLE",
                    ))

        # 6. Git Metadata Check
        git_avail, git_meta = self.query_git_metadata(repo_path)
        if git_avail == GitAvailability.AVAILABLE:
            items.append(ChangeEvidenceItem(
                source_id="CHANGE-GIT-HEAD",
                category=ChangeSourceCategory.APPLICATION_CODE,
                description=f"Git commit {git_meta.get('head_commit', '')[:8]} on branch {git_meta.get('branch')}",
                observed_at_cycle=boundary.failure_cycle,
                metadata=git_meta,
                availability="AVAILABLE",
            ))
        else:
            items.append(ChangeEvidenceItem(
                source_id="CHANGE-GIT-NOT_AVAILABLE",
                category=ChangeSourceCategory.APPLICATION_CODE,
                description=f"Git metadata is {git_avail.value}: {git_meta.get('reason', 'N/A')}",
                observed_at_cycle=boundary.failure_cycle,
                metadata=git_meta,
                availability=git_avail.value,
            ))

        return items
