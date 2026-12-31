#!/bin/bash
# -*- coding: utf-8 -*-
# Run with FigRecipe installed in the active Python environment.
set -euo pipefail

PYTHON="${PYTHON:-python}"
FIGRECIPE=("$PYTHON" -m figrecipe)
OUTPUT_ROOT="$PWD/11_cli_commands_out"
mkdir -p "$OUTPUT_ROOT"
OUTPUT_DIR="$(mktemp -d "$OUTPUT_ROOT/run.XXXXXX")"

show_command() {
    printf '   Command:'
    printf ' %q' "${FIGRECIPE[@]}" "$@"
    printf '\n'
}

run_command() {
    show_command "$@"
    "${FIGRECIPE[@]}" "$@"
}

echo "========================================"
echo "FigRecipe CLI Commands Demo"
echo "========================================"
echo

# Create a sample figure first
echo "1. Creating sample figure..."
"$PYTHON" - "$OUTPUT_DIR/demo.png" <<'PY'
import sys

import figrecipe as fr

fig, ax = fr.subplots()
ax.plot([1, 2, 3, 4, 5], [1, 4, 2, 5, 3], label="Demo", id="line")
ax.set_xlabel("X axis")
ax.set_ylabel("Y axis")
ax.set_title("CLI Demo Figure")
ax.legend()
fr.save(fig, sys.argv[1])
PY
echo

# 2. figrecipe info - Show recipe information
echo "2. figrecipe info - Recipe information"
run_command info "$OUTPUT_DIR/demo.yaml"
echo

# 3. figrecipe reproduce - Reproduce from recipe
echo "3. figrecipe reproduce - Reproduce figure from recipe"
run_command reproduce "$OUTPUT_DIR/demo.yaml" -o "$OUTPUT_DIR/reproduced.png"
echo "   Created: $OUTPUT_DIR/reproduced.png"
echo

# 4. figrecipe validate - Compare two recipe replays
echo "4. figrecipe validate - Compare two recipe replays"
run_command validate "$OUTPUT_DIR/demo.yaml"
echo

# 5. figrecipe crop - Crop whitespace
echo "5. figrecipe crop - Crop whitespace from figure"
run_command crop "$OUTPUT_DIR/demo.png" -o "$OUTPUT_DIR/cropped.png"
echo

# 6. figrecipe extract - Extract data from recipe
echo "6. figrecipe extract - Extract plotted data"
run_command extract "$OUTPUT_DIR/demo.yaml" -o "$OUTPUT_DIR/extracted"
echo

# 7. figrecipe mcp - MCP server commands
echo "7. figrecipe mcp - MCP server (for AI integration)"
show_command mcp start
show_command mcp list-tools
show_command mcp install --claude-code
echo

# 8. figrecipe gui open - GUI editor
echo "8. figrecipe gui open - Launch GUI editor (interactive)"
show_command gui open "$OUTPUT_DIR/demo.yaml"
echo

# Summary
echo "========================================"
echo "CLI Demo Complete"
echo "========================================"
echo "Output files:"
ls -la "$OUTPUT_DIR"/*.{png,yaml}
echo "Extracted data: $OUTPUT_DIR/extracted/"
echo
echo "For help on any command:"
show_command --help
show_command reproduce --help

# EOF
