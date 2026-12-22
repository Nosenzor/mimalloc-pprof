"""Scheduled publication workflows run only in the canonical repository.

A fork inherits every `schedule:` trigger but not the data branches (`benchmark-stats`,
`star-history`) those runs read and publish, so there each one can only fail. Manual dispatch
stays available everywhere. Only the root jobs carry the guard: the jobs that `needs:` them
are skipped with them.
"""

from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
GUARD = "github.event_name != 'schedule' || github.repository == 'zackees/mimalloc-pprof'"
# The workflow-level env names that hold the branch a workflow publishes to.
PUBLISH_ENV = ("PUBLISH_REF", "DATA_BRANCH")


def scheduled_publications() -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        workflow: dict[Any, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
        # YAML 1.1 parses the bare key `on` as the boolean True.
        triggers: Any = workflow.get("on", workflow.get(True))
        env: dict[str, Any] = workflow.get("env") or {}
        if "schedule" in triggers and any(name in env for name in PUBLISH_ENV):
            found[path.name] = workflow["jobs"]
    return found


PUBLICATIONS = scheduled_publications()


def test_every_publication_workflow_is_discovered() -> None:
    assert set(PUBLICATIONS) == {
        "benchmark-latency.yml",
        "benchmark-memory.yml",
        "benchmark-pprof-tax.yml",
        "benchmark-scaling.yml",
        "benchmark-stats.yml",
        "star-history.yml",
    }


@pytest.mark.parametrize("name", sorted(PUBLICATIONS))
def test_root_jobs_skip_the_schedule_outside_the_canonical_repo(name: str) -> None:
    roots = {job_id: job for job_id, job in PUBLICATIONS[name].items() if "needs" not in job}
    assert roots, f"{name}: no root job"
    for job_id, job in roots.items():
        assert GUARD in str(job.get("if", "")), f"{name}:{job_id} runs on a fork's schedule"
