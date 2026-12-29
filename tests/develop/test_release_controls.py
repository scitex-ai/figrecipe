"""The leaf keeps approvals and publication outside shared qualification."""

from pathlib import Path

import yaml

WORKFLOW = (
    Path(__file__).resolve().parents[2]
    / ".github/workflows/pypi-publish-and-github-release-on-tag.yml"
)


def workflow():
    return yaml.safe_load(WORKFLOW.read_text())


def test_the_existing_release_triggers_and_dry_run_default_are_kept():
    data = workflow()
    triggers = data.get("on", data.get(True))
    assert triggers["push"]["tags"] == ["v*"]
    assert triggers["workflow_dispatch"]["inputs"]["publish"]["default"] is False


def test_qualified_hosted_source_and_admitted_native_fallback_are_distinct():
    jobs = workflow()["jobs"]
    hosted = jobs["hosted-qualify"]
    assert "scitex-ai/.github/.github/workflows/release-qualify.yml@" in hosted["uses"]
    assert hosted["with"]["source_commit"] == "${{ needs.preflight.outputs.commit }}"
    assert hosted["with"]["tag"] == "${{ needs.preflight.outputs.tag }}"
    assert "needs.preflight.outputs.runner == 'github'" in hosted["if"]
    assert jobs["admission"]["with"]["runs_on"] == "${{ vars.CI_RUNS_ON }}"
    assert jobs["admission"]["permissions"] == {}
    assert "needs.preflight.outputs.runner == 'organization'" in jobs["build-native"]["if"]
    assert "test-native" in jobs["build-native"]["needs"]


def test_failed_or_skipped_selected_build_cannot_feed_publication():
    jobs = workflow()["jobs"]
    verify = jobs["verify"]
    assert set(verify["needs"]) == {"preflight", "route", "hosted-qualify", "build-native"}
    assert "!cancelled()" in verify["if"]
    for name in ("hosted-qualify", "build-native"):
        assert f"needs.{name}.result == 'success'" in verify["if"]
        assert f"needs.{name}.result == 'skipped'" in verify["if"]
    assert set(jobs["publish"]["needs"]) == {"preflight", "verify"}
    assert "needs.preflight.outputs.publish == 'true'" in jobs["publish"]["if"]
    assert "publish" in jobs["release"]["needs"]


def test_only_approved_leaf_receives_oidc_and_its_input_is_the_verified_artifact():
    data = workflow()
    jobs = data["jobs"]
    publish = jobs["publish"]
    assert data["permissions"] == {"contents": "read"}
    assert [name for name, job in jobs.items()
            if job.get("permissions", {}).get("id-token") == "write"] == ["publish"]
    assert publish["environment"]["name"] == "pypi"
    assert publish["runs-on"] == "ubuntu-24.04"
    approved, download, identity, upload = publish["steps"]
    assert approved["with"]["operation"] == "approved"
    assert download["with"]["artifact-ids"] == "${{ needs.verify.outputs.artifact_id }}"
    assert identity["with"]["operation"] == "verify"
    assert upload["uses"].startswith("pypa/gh-action-pypi-publish@")
    assert upload["with"] == {"packages-dir": "release-bundle/dist/", "skip-existing": False}


def test_frontend_and_native_jobs_use_only_the_admitted_bound_source():
    jobs = workflow()["jobs"]
    for name in ("frontend", "test-native", "build-native"):
        job = jobs[name]
        assert "route" in job["needs"]
        assert "needs.route.outputs.runs_on" in job["runs-on"]
        checkout = next(step for step in job["steps"]
                        if step.get("uses", "").startswith("actions/checkout@"))
        assert checkout["with"]["ref"] == "${{ needs.preflight.outputs.commit }}"
    assert "frontend" in jobs["build-native"]["needs"]
    assert "frontend" in jobs["hosted-qualify"]["needs"]

def test_route_consumers_require_success_without_inherited_skips():
    jobs = workflow()["jobs"]
    for name in ("hosted-qualify", "publish", "release"):
        job = jobs[name]
        assert "!cancelled()" in job["if"]
        for predecessor in job["needs"]:
            assert f"needs.{predecessor}.result == 'success'" in job["if"]


def test_immutable_artifact_ids_extract_into_the_consumers_exact_path():
    jobs = workflow()["jobs"]
    for name, path in (
        ("verify", "incoming"),
        ("publish", "release-bundle"),
        ("release", "release-bundle"),
    ):
        steps = [
            step for step in jobs[name]["steps"]
            if "artifact-ids" in step.get("with", {})
        ]
        assert len(steps) == 1
        assert steps[0]["uses"] == (
            "actions/download-artifact@634f93cb2916e3fdff6788551b99b062d0335ce0"
        )
        assert steps[0]["with"]["path"] == path


def test_only_operator_owns_release_configuration():
    codeowners = WORKFLOW.parent.parent / "CODEOWNERS"
    effective = [
        line.split() for line in codeowners.read_text().splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    assert effective == [
        ["/.github/", "@ywatanabe1989"],
        ["/CODEOWNERS", "@ywatanabe1989"],
        ["/docs/CODEOWNERS", "@ywatanabe1989"],
    ]
