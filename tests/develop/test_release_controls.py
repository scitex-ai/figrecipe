"""Development workflow controls preserve release admission and source identity."""

import os
from pathlib import Path
import subprocess

import pytest
import yaml

# A stall guard, not a performance bound. Git has taken over 5 s on a loaded runner.
STALL_SECONDS = 60
WORKFLOW = (
    Path(__file__).resolve().parents[2]
    / ".github/workflows/pypi-publish-and-github-release-on-tag.yml"
)
ACCEPTED_TAG = "v0.49.0"


def _git(repo, *args):
    return subprocess.run(
        [
            "git", "-C", str(repo), "-c", "user.name=Release fixture",
            "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
            "-c", "core.hooksPath=/dev/null", *args,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=STALL_SECONDS,
    )


@pytest.fixture
def release_repo(tmp_path):
    """Create real tags for a promoted source and an independent newer commit."""
    _git(tmp_path, "init", "-q")
    (tmp_path / "proof").write_text("accepted", encoding="utf-8")
    _git(tmp_path, "add", "proof")
    _git(tmp_path, "commit", "-qm", "accepted fixture")
    _git(tmp_path, "tag", ACCEPTED_TAG)
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    promoted_commit = _git(tmp_path, "rev-parse", "HEAD").stdout.strip()
    (tmp_path / "proof").write_text("not promoted", encoding="utf-8")
    _git(tmp_path, "commit", "-qam", "unpromoted fixture")
    _git(tmp_path, "tag", "v0.49.1")
    newer_commit = _git(tmp_path, "rev-parse", "HEAD").stdout.strip()
    return tmp_path, {"promoted": promoted_commit, "newer": newer_commit}


@pytest.mark.parametrize(
    "event, ref, tag, event_source, accepted",
    [
        ("workflow_dispatch", "refs/heads/main", ACCEPTED_TAG, "promoted", True),
        ("workflow_dispatch", "refs/heads/develop", ACCEPTED_TAG, "promoted", False),
        ("workflow_dispatch", "refs/heads/main", "v00.49.0", "promoted", False),
        ("workflow_dispatch", "refs/heads/main", "0.49.0", "promoted", False),
        ("workflow_dispatch", "refs/heads/main", "v0.49.2", "promoted", False),
        ("workflow_dispatch", "refs/heads/main", "v0.49.1", "promoted", False),
        ("push", "refs/tags/v0.49.0", ACCEPTED_TAG, "promoted", True),
        ("push", "refs/tags/v0.49.0", ACCEPTED_TAG, "newer", False),
        ("push", "refs/tags/v0.49.1", "v0.49.1", "newer", False),
    ],
)
def test_resolve_checks_canonical_tag_event_and_main_ancestry(
    release_repo, event, ref, tag, event_source, accepted
):
    # Arrange
    repo, commits = release_repo
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]
    step = next(step for step in jobs["resolve"]["steps"] if step.get("id") == "release-source")
    output = repo / "output"
    output.write_text("", encoding="utf-8")
    env = dict(
        os.environ,
        GITHUB_EVENT_NAME=event,
        GITHUB_REF=ref,
        GITHUB_SHA=commits[event_source],
        GITHUB_OUTPUT=str(output),
        RELEASE_TAG=tag,
    )
    expected = f"version={tag}\ncommit={commits['promoted']}\n" if accepted else ""

    # Act
    result = subprocess.run(
        ["bash", "-euo", "pipefail"],
        input=step["run"],
        text=True,
        cwd=repo,
        env=env,
        capture_output=True,
        timeout=STALL_SECONDS,
    )

    # Assert
    assert (result.returncode == 0, output.read_text(encoding="utf-8")) == (
        accepted, expected
    )


@pytest.mark.parametrize("job", ["frontend", "test", "build", "publish", "release"])
def test_every_native_release_job_requires_admitted_organization_cpu_destination(job):
    # Arrange
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]

    # Act
    route = str(jobs[job]["runs-on"])

    # Assert
    assert (
        "runner-admission" in jobs[job]["needs"],
        "native_authorized" in route,
        '"group":"Organization"' in route,
        "scitex-org-cpu" in route,
        jobs["runner-admission"]["permissions"],
    ) == (True, True, True, True, {})


@pytest.mark.parametrize("job", ["frontend", "test", "build"])
def test_qualification_uses_the_commit_resolved_by_the_main_ancestry_gate(job):
    # Arrange
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]

    # Act
    checkout = next(step for step in jobs[job]["steps"] if step.get("uses") == "actions/checkout@v4")

    # Assert
    assert ("resolve" in jobs[job]["needs"], checkout["with"]["ref"]) == (
        True, "${{ needs.resolve.outputs.commit }}"
    )


def test_publisher_is_bound_to_the_build_source_and_manual_main_dispatch():
    # Arrange
    jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]
    publish = jobs["publish"]
    gate = jobs["authorize-publication"]

    # Act
    checkout = next(step for step in publish["steps"] if step.get("uses") == "actions/checkout@v4")

    # Assert
    assert (
        checkout["with"]["ref"],
        jobs["build"]["needs"],
        publish["needs"],
        publish["permissions"],
        publish["environment"]["name"],
        gate["if"],
        "sync-main" in jobs,
    ) == (
        "${{ needs.build.outputs.source_sha }}",
        ["resolve", "test", "frontend", "runner-admission"],
        ["build", "runner-admission", "authorize-publication"],
        {"id-token": "write", "contents": "read"},
        "pypi",
        "github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main'",
        False,
    )
