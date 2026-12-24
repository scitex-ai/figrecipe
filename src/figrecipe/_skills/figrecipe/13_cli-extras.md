---
description: |
  [TOPIC] Cli Extras
  [DETAILS] diagram, style, fonts, MCP, skills, completion.
tags: [figrecipe-cli-extras, figrecipe]
---


# CLI Extras

Companion to [11_cli-reference.md](11_cli-reference.md).

## Diagram

### figrecipe diagram

```bash
figrecipe diagram create flow.mmd --type workflow
figrecipe diagram render flow.mmd flow.png
figrecipe diagram --help
```

## Style & Appearance

### figrecipe style

```bash
figrecipe style list              # list all presets
figrecipe style show SCITEX       # show preset details
```

`style apply` and `style reset` act on their own process only. To use a style call
`fr.load_style("SCITEX")` in the script or pass `figrecipe plot --style SCITEX`.

### figrecipe list-fonts

```bash
figrecipe list-fonts              # list available fonts
figrecipe list-fonts --check Arial
```

## Integration

### figrecipe mcp

```bash
figrecipe mcp start               # start MCP server
figrecipe mcp list-tools          # list the tools
figrecipe mcp install             # print how to install; writes nothing
figrecipe mcp install --claude-code   # print the config block to paste
```

### figrecipe skills

```bash
figrecipe skills list             # list available skills
figrecipe skills get SKILL        # show a specific skill
figrecipe skills get plot-types   # example: show plot-types skill
```

### figrecipe list-python-apis

```bash
figrecipe list-python-apis        # list all public Python API functions
```

## Utility

### Shell completion

```bash
figrecipe print-shell-completion --shell bash     # print the script
figrecipe install-shell-completion --shell bash   # install it
```

### figrecipe show-version

```bash
figrecipe show-version
```
