---
description: |
  [TOPIC] Cli Reference
  [DETAILS] all commands with options and examples.
tags: [figrecipe-cli-reference, figrecipe]
---


# CLI Reference

Entry point: `figrecipe` (installed by `pip install figrecipe`).

```bash
figrecipe --help
figrecipe --version
figrecipe --help-recursive    # full help for all commands
```

## Figure Creation

### figrecipe plot

Create a figure from a declarative YAML/JSON spec file.

```bash
figrecipe plot spec.yaml
figrecipe plot spec.yaml -o figure.png
figrecipe plot spec.yaml -f pdf --dpi 600
figrecipe plot spec.yaml --style SCITEX
figrecipe plot spec.yaml --show              # display interactively
figrecipe plot spec.yaml --save-recipe       # also save .yaml recipe
```

Options: `-o/--output`, `-f/--format [png|pdf|svg]`, `--dpi`, `--style`, `--show`, `--save-recipe`

### figrecipe reproduce

Recreate a figure from a saved YAML recipe.

```bash
figrecipe reproduce recipe.yaml
figrecipe reproduce recipe.yaml -o output.png
figrecipe reproduce recipe.yaml -f pdf --dpi 600
figrecipe reproduce recipe.yaml --show
```

Options: `-o/--output`, `-f/--format [png|pdf|svg]`, `--dpi`, `--show`

### figrecipe compose

Combine recipes, images or bundle folders into one figure. Every panel keeps the
size it was saved with.

```bash
figrecipe compose panel_a.yaml panel_b.yaml -o composed.png
figrecipe compose a.png b.png c.png -o out.png --layout horizontal
figrecipe compose a.png b.png c.png d.png -o out.png --layout grid --cols 2
figrecipe compose a.png b.png -o out.png --layout vertical --dpi 600
```

Options: `-o/--output` (required), `--layout [horizontal|vertical|grid]`, `--cols`, `--dpi`

### figrecipe gui

Launch the interactive GUI editor. `gui` is a command group with four
verbs: `open` (auto-serves a background server if needed, then opens the
browser), `serve` (foreground server), `status`, and `stop`.

```bash
figrecipe gui open
figrecipe gui open recipe.yaml
figrecipe gui open recipe.yaml --port 8080
figrecipe gui open recipe.yaml --desktop     # native window (requires figrecipe[desktop])
figrecipe gui status                         # is a server running? where?
figrecipe gui stop -y                        # stop the running server
```

## Image Processing

### figrecipe convert

Convert figure between formats.

```bash
figrecipe convert figure.yaml -f svg
figrecipe convert figure.yaml -f pdf -o figure.pdf --dpi 600
figrecipe convert figure.png -f pdf
```

`-f` is required. The source is a recipe or a raster image; PDF and EPS cannot be
read. Only a recipe gives a vector figure.

### figrecipe crop

Crop whitespace from a figure image. Requires `figrecipe[imaging]`.

```bash
figrecipe crop figure.png
figrecipe crop figure.png -o figure_tight.png
figrecipe crop figure.png --margin 2mm
figrecipe crop figure.png --margin 10px
figrecipe crop figure.png --overwrite
```

Options: `-o/--output`, `--margin` (e.g., `2mm`, `10px`, default `1mm`), `--overwrite`

### figrecipe diff

Report pixel-difference statistics between two images. This command does not
write a difference image and has no `-o` option. See `04_cli-reference.md` for
the canonical command inventory and global-option scope.

```bash
figrecipe diff old.png new.png --json
figrecipe --json diff old.png new.png
```

Both forms return the same statistics, including `is_match`; a completed
comparison exits 0 even for different images. Owning controls:
`tests/figrecipe/_cli/test__diff.py`.

### figrecipe show-hitmap

Draw where two images differ.

```bash
figrecipe show-hitmap old.png new.png -o hitmap.png
```

## Data & Validation

### figrecipe extract

Extract data arrays from a figure.

```bash
figrecipe extract recipe.yaml
figrecipe extract recipe.yaml -o data/ -f csv   # a folder; csv, npz or json
```

### figrecipe validate

Check that two replays of a recipe agree. It does not compare with the original
figure.

```bash
figrecipe validate recipe.yaml
figrecipe validate recipe.yaml --threshold 50.0
figrecipe validate recipe.yaml --strict         # threshold = 0
figrecipe validate recipe.yaml -q               # quiet: PASS/FAIL only
```

Options: `--threshold` (MSE, default 100), `--strict`, `-q/--quiet`

### figrecipe info

Show recipe metadata.

```bash
figrecipe info recipe.yaml
```

## More

- Diagram, Style, Fonts, MCP, Skills, Completion, Version — see [13_cli-extras.md](13_cli-extras.md)
