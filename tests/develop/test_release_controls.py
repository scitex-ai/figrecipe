"""Local verification of release admission and promoted artifact handoff."""

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml
from hatchling.builders.sdist import SdistBuilder
from hatchling.builders.wheel import WheelBuilder

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

REPO = Path(__file__).resolve().parents[2]
WORKFLOW = REPO / ".github/workflows/pypi-publish-and-github-release-on-tag.yml"
VERSION = tomllib.loads((REPO / "pyproject.toml").read_text())["project"]["version"]
STALL_SECONDS = 60


def _git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=STALL_SECONDS,
    ).stdout.strip()


@pytest.fixture
def jobs():
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]


@pytest.fixture
def release_repo(tmp_path):
    """Create a promoted source commit from the package release metadata."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "Release fixture")
    _git(repo, "config", "user.email", "fixture@example.invalid")
    _git(repo, "config", "commit.gpgsign", "false")
    for name in ("pyproject.toml", "CHANGELOG.md"):
        (repo / name).write_bytes((REPO / name).read_bytes())
    _git(repo, "add", "pyproject.toml", "CHANGELOG.md")
    _git(repo, "commit", "-qm", "Promoted source")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    return repo


@pytest.mark.parametrize(
    "case, message",
    [
        ("valid", ""),
        ("outside-main", "is not a step of main"),
        ("version-mismatch", "pyproject.toml says"),
        ("missing-release-notes", "CHANGELOG.md says nothing"),
    ],
)
def test_release_source_requires_main_version_and_notes(
    jobs, release_repo, tmp_path, case, message
):
    # Arrange
    tag = f"v{VERSION}"
    if case == "outside-main":
        _git(release_repo, "commit", "--allow-empty", "-qm", "Unpromoted source")
    elif case == "version-mismatch":
        tag = "v9999.0.0"
    elif case == "missing-release-notes":
        (release_repo / "CHANGELOG.md").write_text(
            f"## [{VERSION}]\n\n## [Older]\nOlder notes\n"
        )
    step = next(step for step in jobs["prove"]["steps"] if step.get("id") == "commit")
    output = tmp_path / "output"
    output.touch()
    env = dict(
        os.environ, TAG=tag, RUNNER_TEMP=str(tmp_path), GITHUB_OUTPUT=str(output)
    )
    expected_commit = _git(release_repo, "rev-parse", "HEAD")

    # Act
    result = subprocess.run(
        ["bash"],
        input=step["run"],
        text=True,
        cwd=release_repo,
        env=env,
        capture_output=True,
        timeout=STALL_SECONDS,
    )

    # Assert
    assert (
        result.returncode == 0,
        message in result.stdout + result.stderr,
        output.read_text(),
    ) == (not message, True, "" if message else f"commit={expected_commit}\n")


def test_release_build_checks_out_proven_commit(jobs):
    # Arrange
    build = jobs["build"]

    # Act
    checkout = next(
        step
        for step in build["steps"]
        if step.get("uses", "").startswith("actions/checkout@")
    )

    # Assert
    assert (
        build["needs"],
        checkout["with"]["ref"],
        checkout["with"]["persist-credentials"],
    ) == ("prove", "${{ needs.prove.outputs.commit }}", False)


@pytest.mark.parametrize("name", ["inspect", "install", "publish", "github-release"])
def test_release_consumers_download_the_build_artifact_by_id(jobs, name):
    # Arrange
    steps = jobs[name]["steps"]

    # Act
    download = next(
        step
        for step in steps
        if step.get("uses", "").startswith("actions/download-artifact@")
    )

    # Assert
    assert download["with"]["artifact-ids"] == "${{ needs.build.outputs.artifact }}"


def test_pypi_publication_requires_proof_inspection_and_install(jobs):
    # Arrange
    publish = jobs["publish"]

    # Act
    upload = next(
        step
        for step in publish["steps"]
        if step.get("uses", "").startswith("pypa/gh-action-pypi-publish@")
    )

    # Assert
    assert (
        publish["needs"],
        publish["permissions"],
        publish["environment"]["name"],
        upload["with"]["packages-dir"],
    ) == (
        ["prove", "build", "inspect", "install"],
        {"contents": "read", "id-token": "write"},
        "pypi",
        "dist/",
    )


def test_release_inputs_contain_no_machine_local_project_paths():
    # Arrange
    files = {
        item.relative_path
        for builder in (SdistBuilder(str(REPO)), WheelBuilder(str(REPO)))
        for item in builder.recurse_included_files()
    }

    # Act
    scan = subprocess.run(
        ["grep", "-IlE", "/home/[[:alnum:]_-]+/proj/", "--", *sorted(files)],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=STALL_SECONDS,
    )

    # Assert
    assert scan.returncode == 1, scan.stdout + scan.stderr


def test_sdist_ships_gallery_scripts_without_their_run_records():
    # Arrange
    builder = SdistBuilder(str(REPO))

    # Act
    files = {item.relative_path for item in builder.recurse_included_files()}
    records = sorted(
        name
        for name in files
        if name.startswith("examples/") and name.split("/", 2)[1].endswith("_out")
    )

    # Assert
    assert ("examples/09_diagram.py" in files, records) == (True, [])


def test_tracked_embedded_editor_uses_the_package_version():
    # Arrange
    bundle = REPO / "src/figrecipe/_django/static/figrecipe"
    manifest = json.loads((bundle / ".vite/manifest.json").read_text())
    workspace = manifest["src/workspace.ts"]
    mobile = next(
        manifest[name]
        for name in workspace["imports"]
        if manifest[name]["name"] == "mobile"
    )

    # Act
    bundled = [(bundle / entry["file"]).read_text() for entry in (workspace, mobile)]

    # Assert
    assert all(json.dumps(VERSION) in code for code in bundled)
