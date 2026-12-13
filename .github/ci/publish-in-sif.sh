#!/usr/bin/env bash
# Runs INSIDE the reused scitex-ci SIF (apptainer exec — invoked via
# exec-in-sif.sh). Publishes ./dist/* to PyPI via MANUAL OIDC Trusted
# Publishing, then twine upload.
#
# WHY manual OIDC (not pypa/gh-action-pypi-publish): that action is a Docker
# container action. Self-hosted Spartan compute nodes have NO Docker, so the
# action cannot run there. PyPI Trusted Publishing is just an OIDC token
# exchange over plain HTTPS, so we do it by hand:
#
#   1. Ask the GitHub Actions OIDC provider for a JWT with audience=pypi,
#      using the per-job ACTIONS_ID_TOKEN_REQUEST_{TOKEN,URL} env vars (present
#      because the publish job declares `permissions: id-token: write`).
#      apptainer exec (no --cleanenv) passes those host env vars into the SIF.
#   2. Exchange that JWT at PyPI's mint-token endpoint for a short-lived,
#      scope-limited PyPI API token.
#   3. twine upload dist/* with TWINE_USERNAME=__token__ and that minted token.
#
# This requires a Trusted Publisher to be configured on PyPI for
# (project=figrecipe, owner=scitex-ai, repo=figrecipe,
#  workflow=pypi-publish-and-github-release-on-tag.yml). It already is — the
# previous releases published via the Docker action under the same trusted
# publisher; only the *client* changes here, not PyPI's trust config.
#
# Python and the installed Twine client run inside the SIF.
#
# Fail-loud (operator directive): every step asserts non-empty output and
# `set -euo pipefail`; any failure is a HARD error with the exact cause, never
# a silent skip.
set -euo pipefail

V="${1:-3.12}"
VENV="/opt/venv-$V"
PY="$VENV/bin/python"
test -x "$PY" || {
    echo "::error::baked python missing in $VENV — rebuild the SIF: scitex-container apptainer build ci-cpu"
    exit 1
}

export LC_ALL=C.UTF-8 LANG=C.UTF-8

# dist/ must already hold the artifacts (downloaded by the publish job before
# this script runs). Fail loud if empty.
if [ ! -d dist ] || [ -z "$(ls -A dist 2>/dev/null)" ]; then
    echo "::error::dist/ is empty — nothing to publish (download the build artifact first)"
    exit 1
fi
echo "=== dist to publish ==="
ls -l dist

# --- writable scratch (compute-node HOME is RO inside the container) ---
# RUN-UNIQUE (incident 2026-07-12, same fix as run-in-sif.sh/build-in-sif.sh):
# suffix with the run id so this run's path can never collide with a stuck
# leftover from a prior run; old-path cleanup is best-effort, not fatal.
# The run-unique name fixed a collision and created a LEAK: the `rm -rf` below
# runs at START on the path this run is about to CREATE, so it never removes the
# PREVIOUS run's directory. See the long note in run-in-sif.sh — 270G of orphaned
# scratch on scitex-02, 2026-08-09. Same fix here.
RUN_TAG="${GITHUB_RUN_ID:-local}-${GITHUB_RUN_ATTEMPT:-$$}"
TMPDIR="${TMPDIR:?verified wrapper must supply owned scratch}/publish-figrecipe-$V-$RUN_TAG"
export TMPDIR
trap 'rm -rf "$TMPDIR" 2>/dev/null || true' EXIT
rm -rf "$TMPDIR" 2>/dev/null || echo "warning: pre-existing $TMPDIR not fully removable, continuing (run-unique path avoids reusing it)"
mkdir -p "$TMPDIR/site" "$TMPDIR/uv-cache" "$TMPDIR/scitex" "$TMPDIR/pycache"
export SCITEX_DIR="$TMPDIR/scitex" PYTHONPYCACHEPREFIX="$TMPDIR/pycache"

# Cleanup is limited to this invocation's fresh owned scratch.
export UV_CACHE_DIR="$TMPDIR/uv-cache"
export XDG_CACHE_HOME="$TMPDIR"
export PIP_CACHE_DIR="$TMPDIR/pip-cache"
unset VIRTUAL_ENV || true
export PATH="$VENV/bin:$PATH"

# Only the trusted publisher helper receives the job's OIDC variables.
env -u ACTIONS_ID_TOKEN_REQUEST_TOKEN -u ACTIONS_ID_TOKEN_REQUEST_URL \
    uv pip install --python "$PY" --target="$TMPDIR/site" twine
export PYTHONPATH="$TMPDIR/site${PYTHONPATH:+:$PYTHONPATH}"

"$PY" .github/ci/publish-oidc.py
echo "PUBLISH-OK: figrecipe wheel and source archive uploaded via PyPI Trusted Publishing"
