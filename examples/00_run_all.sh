#!/bin/bash
# -*- coding: utf-8 -*-
# File: ./examples/00_run_all.sh
# Run the non-interactive Python examples in sequence.

set -euo pipefail
shopt -s nullglob

usage() {
    cat <<'EOF'
Usage: ./examples/00_run_all.sh [-h | --help]

Run the non-interactive gallery examples. Each run saves its outputs and
run.log under 00_run_all_out/ in the current directory.
Set PYTHON to use a different interpreter (default: python).
EOF
}

if (($#)); then
    if [[ $# -eq 1 && ( $1 == -h || $1 == --help ) ]]; then
        usage
        exit 0
    fi
    printf 'Unexpected arguments. Run without arguments to start the gallery.\n' >&2
    usage >&2
    exit 2
fi

THIS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python}"
# Preserve relative interpreter paths from the examples directory.
if [[ "$PYTHON" == */* && "$PYTHON" != /* ]]; then
    PYTHON="$THIS_DIR/$PYTHON"
fi
if ! PYTHON_EXECUTABLE="$(type -P -- "$PYTHON")"; then
    printf 'Python interpreter not found or not executable: %s\n' "$PYTHON" >&2
    printf 'Set PYTHON to the executable in your FigRecipe environment.\n' >&2
    exit 127
fi
# Keep the interpreter found from the invocation directory even after cd.
if [[ "$PYTHON_EXECUTABLE" != /* ]]; then
    PYTHON_EXECUTABLE="$PWD/$PYTHON_EXECUTABLE"
fi

OUTPUT_ROOT="$PWD/00_run_all_out"
mkdir -p "$OUTPUT_ROOT"
OUTPUT_DIR="$(mktemp -d "$OUTPUT_ROOT/run.XXXXXX")"
LOG_PATH="$OUTPUT_DIR/run.log"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m'

log() { echo -e "$1" | tee -a "$LOG_PATH"; }

main() {
    cd "$OUTPUT_DIR"

    log "========================================"
    log "FigRecipe Examples Runner"
    log "========================================"
    log ""

    # Skip interactive examples and demos with special inputs or expected errors.
    local SKIP_PATTERNS="editor|gui|mcp|check_api|^13_diagram_icons\.py$"
    SKIP_PATTERNS+="|^09b_diagram_NG_patterns\.py$|^10a_figrecipe_concept_diagram_error\.py$"

    local -a SCRIPTS=("$THIS_DIR"/[0-9][0-9]*.py)
    local TOTAL=${#SCRIPTS[@]}
    local COUNT=0
    local PASSED=0
    local FAILED=0

    for script in "${SCRIPTS[@]}"; do
        local name
        name=$(basename "$script")

        # Skip interactive examples
        if echo "$name" | grep -qiE "$SKIP_PATTERNS"; then
            log "${YELLOW}[SKIP]${NC} $name (interactive/special)"
            continue
        fi

        COUNT=$((COUNT + 1))
        log ""
        log "[$COUNT/$TOTAL] Running $name..."

        if SCITEX_SESSION_OUT_DIR="$OUTPUT_DIR" "$PYTHON_EXECUTABLE" "$script" >>"$LOG_PATH" 2>&1; then
            log "${GREEN}[PASS]${NC} $name"
            PASSED=$((PASSED + 1))
        else
            log "${RED}[FAIL]${NC} $name (see $LOG_PATH)"
            FAILED=$((FAILED + 1))
        fi
    done

    log ""
    log "========================================"
    log "Results: $PASSED passed, $FAILED failed, $((TOTAL - COUNT)) skipped"
    log "========================================"
    log ""
    log "Output directories:"
    local -a OUTPUT_DIRS=(*_out/)
    if ((${#OUTPUT_DIRS[@]})); then
        printf '%s\n' "${OUTPUT_DIRS[@]}" | tee -a "$LOG_PATH"
    else
        log "(none)"
    fi
    log ""
    log "Run directory: $OUTPUT_DIR"
    log "Log: $LOG_PATH"
    ((FAILED == 0))
}

main "$@"

# EOF
