#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI commands for diagram creation and manipulation."""

from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.syntax import Syntax

from .._utils._console import render_rich
from ._json_output import json_requested as _json_requested

console = Console()


def _check_diagram_destinations(source: Path, *destinations: Path) -> None:
    from .._api._save_config import paths_overlap

    if paths_overlap(destinations, [source]):
        raise click.UsageError(
            "The output would overwrite the source diagram. Choose a different output path."
        )


@click.group()
def diagram():
    """Create and manage diagrams (flowcharts, pipelines, etc.)."""
    pass


@diagram.command("create")
@click.argument("output", type=click.Path())
@click.option(
    "--type",
    "-t",
    "diagram_type",
    type=click.Choice(["workflow", "decision", "pipeline", "hierarchy"]),
    default="workflow",
    help="Diagram type (default: workflow)",
)
@click.option("--title", help="Diagram title")
@click.option("--column", type=click.Choice(["single", "double"]), default="single")
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["mermaid", "graphviz", "yaml"]),
    default="mermaid",
    help="Output format (default: mermaid)",
)
@click.option("--dry-run", is_flag=True, help="Print plan without writing.")
@click.option(
    "-y", "--yes", is_flag=True, help="Suppress interactive confirmation (assume yes)."
)
def create(
    output: str,
    diagram_type: str,
    title: Optional[str],
    column: str,
    output_format: str,
    dry_run: bool,
    yes: bool,
):
    """Create a new diagram from command line.

    \b
    Example:
      $ figrecipe diagram create workflow.mmd --type pipeline --title "Data Pipeline"
      $ figrecipe diagram create plan.dot -f graphviz --dry-run
    """
    if dry_run:
        click.echo(
            f"DRY RUN — would create {output} (type={diagram_type}, format={output_format})"
        )
        return
    from .._diagram import GraphDiagram

    d = GraphDiagram(type=diagram_type, title=title or "", column=column)
    output_path = Path(output)

    if output_format == "mermaid":
        content = d.to_mermaid(output_path)
    elif output_format == "graphviz":
        content = d.to_graphviz(output_path)
    else:
        content = d.to_yaml(output_path)

    render_rich(f"[green]✓[/green] Created diagram: {output_path}", __name__)
    render_rich(
        Syntax(content, "text" if output_format == "yaml" else output_format), __name__
    )


@diagram.command("convert")
@click.argument("input", type=click.Path(exists=True))
@click.argument("output", type=click.Path())
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["mermaid", "graphviz", "yaml"]),
    help="Output format (auto-detected from extension if not specified)",
)
@click.option("--dry-run", is_flag=True, help="Print plan without writing.")
@click.option(
    "-y", "--yes", is_flag=True, help="Suppress interactive confirmation (assume yes)."
)
def convert(
    input: str, output: str, output_format: Optional[str], dry_run: bool, yes: bool
):
    """Convert diagram between formats.

    \b
    Example:
      $ figrecipe diagram convert workflow.yaml workflow.mmd
      $ figrecipe diagram convert workflow.mmd workflow.dot -f graphviz
      $ figrecipe diagram convert plan.yaml plan.dot --dry-run
    """
    if dry_run:
        click.echo(
            f"DRY RUN — would convert {input} -> {output} (format={output_format})"
        )
        return
    from .._diagram import GraphDiagram

    input_path = Path(input)
    output_path = Path(output)
    _check_diagram_destinations(input_path, output_path)

    # Load diagram
    if input_path.suffix in (".yaml", ".yml"):
        d = GraphDiagram.from_yaml(input_path)
    elif input_path.suffix == ".mmd":
        d = GraphDiagram.from_mermaid(input_path)
    else:
        render_rich(
            f"[red]Error:[/red] Unknown input format: {input_path.suffix}", __name__
        )
        raise SystemExit(1)

    # Detect output format
    if output_format is None:
        if output_path.suffix == ".mmd":
            output_format = "mermaid"
        elif output_path.suffix in (".dot", ".gv"):
            output_format = "graphviz"
        elif output_path.suffix in (".yaml", ".yml"):
            output_format = "yaml"
        else:
            output_format = "mermaid"

    # Save
    if output_format == "mermaid":
        d.to_mermaid(output_path)
    elif output_format == "graphviz":
        d.to_graphviz(output_path)
    else:
        d.to_yaml(output_path)

    render_rich(f"[green]✓[/green] Converted: {input_path} → {output_path}", __name__)


@diagram.command("show-info")
@click.argument("path", type=click.Path(exists=True))
@click.option("--json", "as_json", is_flag=True, help="Emit machine-readable JSON.")
def info(path: str, as_json: bool):
    """Show information about a diagram file.

    Example:
        figrecipe diagram show-info workflow.yaml
    """
    import json as _json

    from .._diagram import GraphDiagram

    input_path = Path(path)

    # Load diagram
    if input_path.suffix in (".yaml", ".yml"):
        d = GraphDiagram.from_yaml(input_path)
    elif input_path.suffix == ".mmd":
        d = GraphDiagram.from_mermaid(input_path)
    else:
        render_rich(f"[red]Error:[/red] Unknown format: {input_path.suffix}", __name__)
        raise SystemExit(1)

    column = (
        d.spec.paper.column.value
        if hasattr(d.spec.paper.column, "value")
        else d.spec.paper.column
    )
    payload = {
        "path": str(input_path),
        "type": d.spec.type.value,
        "title": d.spec.title or "",
        "nodes": len(d.spec.nodes),
        "edges": len(d.spec.edges),
        "groups": len(d.spec.layout.groups),
        "column": column,
    }
    if _json_requested(as_json):
        click.echo(_json.dumps(payload, indent=2))
        return

    render_rich(f"[bold]Diagram Info:[/bold] {input_path}", __name__)
    render_rich(f"  Type: {payload['type']}", __name__)
    render_rich(f"  Title: {payload['title'] or '(none)'}", __name__)
    render_rich(f"  Nodes: {payload['nodes']}", __name__)
    render_rich(f"  Edges: {payload['edges']}", __name__)
    render_rich(f"  Groups: {payload['groups']}", __name__)
    render_rich(f"  Column: {payload['column']}", __name__)


@diagram.command("show-presets")
@click.option("--json", "as_json", is_flag=True, help="Emit machine-readable JSON.")
def presets(as_json: bool):
    """List available diagram presets.

    \b
    Example:
      $ figrecipe diagram show-presets
    """
    import json as _json

    from .._diagram import list_presets as list_diagram_presets

    preset_info = list_diagram_presets()
    if _json_requested(as_json):
        click.echo(_json.dumps(preset_info, indent=2))
        return

    render_rich("[bold]Available Diagram Presets:[/bold]", __name__)
    for name, desc in preset_info.items():
        render_rich(f"  [cyan]{name}[/cyan]: {desc}", __name__)


@diagram.command("split")
@click.argument("input", type=click.Path(exists=True))
@click.option("--max-nodes", "-n", default=12, help="Max nodes per split (default: 12)")
@click.option(
    "--strategy",
    "-s",
    type=click.Choice(["by_groups", "by_articulation"]),
    default="by_groups",
    help="Split strategy",
)
@click.option("--output-dir", "-o", type=click.Path(), help="Output directory")
def split(input: str, max_nodes: int, strategy: str, output_dir: Optional[str]):
    """Split a large diagram into multiple parts.

    Example:
        figrecipe diagram split large_workflow.yaml --max-nodes 8 -o parts/
    """
    from .._diagram import GraphDiagram

    input_path = Path(input)

    if input_path.suffix in (".yaml", ".yml"):
        d = GraphDiagram.from_yaml(input_path)
    else:
        render_rich("[red]Error:[/red] Split only supports YAML input", __name__)
        raise SystemExit(1)

    parts = d.split(max_nodes=max_nodes, strategy=strategy)

    if len(parts) == 1:
        render_rich("[yellow]Note:[/yellow] Diagram doesn't need splitting", __name__)
        return

    out_dir = Path(output_dir) if output_dir else input_path.parent
    destinations = [
        out_dir / f"{input_path.stem}_part{i}.mmd" for i in range(1, len(parts) + 1)
    ]
    _check_diagram_destinations(input_path, *destinations)
    out_dir.mkdir(parents=True, exist_ok=True)

    for part, out_path in zip(parts, destinations):
        part.to_mermaid(out_path)
        render_rich(
            f"[green]✓[/green] Created: {out_path} ({len(part.spec.nodes)} nodes)",
            __name__,
        )

    render_rich(f"\n[bold]Split into {len(parts)} parts[/bold]", __name__)


@diagram.command("render")
@click.argument("input", type=click.Path(exists=True))
@click.argument("output", type=click.Path())
@click.option(
    "--format",
    "-f",
    type=click.Choice(["png", "svg", "pdf"]),
    help="Output format (auto-detected from extension)",
)
@click.option(
    "--backend",
    "-b",
    type=click.Choice(["auto", "mermaid-cli", "graphviz", "mermaid.ink"]),
    default="auto",
    help="Rendering backend. mermaid.ink is a website that gets the text of the diagram.",
)
@click.option("--scale", "-s", default=2.0, help="Scale factor (default: 2.0)")
def render(
    input: str,
    output: str,
    format: Optional[str],
    backend: str,
    scale: float,
):
    """Render diagram to image (PNG, SVG, PDF).

    Example:
        figrecipe diagram render workflow.yaml workflow.png
        figrecipe diagram render workflow.mmd output.svg --backend mermaid.ink
    """
    from .._diagram import GraphDiagram

    input_path = Path(input)
    output_path = Path(output)
    _check_diagram_destinations(input_path, output_path)

    # Auto-detect format from extension
    if format is None:
        format = output_path.suffix.lstrip(".").lower()
        if format not in ("png", "svg", "pdf"):
            format = "png"

    # Load diagram
    if input_path.suffix in (".yaml", ".yml"):
        d = GraphDiagram.from_yaml(input_path)
    elif input_path.suffix == ".mmd":
        d = GraphDiagram.from_mermaid(input_path)
    else:
        render_rich(
            f"[red]Error:[/red] Unknown input format: {input_path.suffix}", __name__
        )
        raise SystemExit(1)

    try:
        result = d.render(output_path, format=format, backend=backend, scale=scale)
        render_rich(f"[green]✓[/green] Rendered: {result}", __name__)
    except RuntimeError as e:
        raise click.ClickException(str(e)) from e


@diagram.command("show-backends")
@click.option("--json", "as_json", is_flag=True, help="Emit machine-readable JSON.")
def backends(as_json: bool):
    """Show available rendering backends and their status.

    \b
    Example:
      $ figrecipe diagram show-backends
    """
    import json as _json

    from .._diagram._shared._render import get_available_backends

    backend_info = get_available_backends()
    if _json_requested(as_json):
        click.echo(_json.dumps(backend_info, indent=2))
        return

    render_rich("[bold]Diagram Rendering Backends:[/bold]", __name__)
    for name, info in backend_info.items():
        status = "[green]✓[/green]" if info["available"] else "[red]✗[/red]"
        render_rich(f"  {status} {name}", __name__)
        render_rich(f"      Formats: {', '.join(info['formats'])}", __name__)
        if not info["available"]:
            render_rich(f"      Install: {info['install']}", __name__)
