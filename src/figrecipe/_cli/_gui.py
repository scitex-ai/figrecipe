#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/figrecipe/_cli/_gui.py

"""`gui` command group (browser-based editor): open / serve / status / stop.

Follows the scitex-dev fleet CLI canon (19_gui-commands.md §12): one `gui`
group with exactly four verbs. `serve` runs in the FOREGROUND; `open`
auto-serves a detached server when none is running, then opens the browser.
Runtime state lives in `_gui_runtime` so status/stop work from a fresh
shell. Ported from scitex-writer's `_cli/commands/gui.py`
(card: figrecipe-gui-cli-noun-verb-normalize-20260712).

figrecipe's own argument semantics are preserved from the previous flat
`start-gui` command: the positional arg is `source` (a .yaml recipe path,
bundle, or directory — not scitex-writer's `project`), and a directory
without `recipe.yaml` resolves to a browse-root `working_dir` instead of a
specific recipe.

`gui` is a DefaultGroup (`_DefaultGroup` below): a bare `figrecipe gui
[SOURCE]` still works exactly like the old flat `start-gui` did (defaults
to the `open` verb) alongside the explicit `gui open`/`gui serve`/`gui
status`/`gui stop` subcommands — required because `scitex-plt` (an alias
console-script pointing at this same CLI) invokes `gui serve` directly, and
existing callers/docs also invoke bare `gui <source>`. Both must resolve.

`start-gui` remains as a hidden warn-forward alias for one deprecation
cycle, keeping its original `--force`/`--yes` options so existing scripts
don't break mid-cycle; the new `gui open`/`gui serve` do NOT expose
`--force` — `gui stop -y` is the direct, tracked replacement for killing a
server this CLI started. `_kill_port` is kept as a private helper used only
by the deprecated alias's `--force` path (untracked stray processes holding
the port are out of scope for the new lifecycle; users can reach for
`fuser`/`lsof` directly, matching this project's simplicity-first stance).

`gui serve` binds its port fixed-or-fail-loud (see `_port_is_free` /
`_port_holder`) and refuses to start a second instance when one is already
tracked as running (see the `_gui_runtime.status()` check at the top of
`gui_serve`) — ported from scitex-writer#312, which fixed the exact same
"silently stacks duplicate instances on the next free port" incident.
"""

from __future__ import annotations

import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlencode

import click

from . import _gui_runtime
from ._gui_click import _DefaultGroup, _kill_port, _port_holder, _port_is_free
from ._json_output import json_requested

DEFAULT_PORT = _gui_runtime.DEFAULT_PORT


def _ensure():
    """Return the graphical editor callable, or say exactly how to get its deps.

    `figrecipe gui` needs the [editor] extra (django, Pillow), which are not in the
    bare `pip install figrecipe`. Probe `import django` directly, because
    `figrecipe.gui` is the public API *function* (see `__init__`'s lazy
    `__getattr__`), not a module: importing it succeeds even with the editor
    extra missing, and the `import django` only fires later, inside
    `_editor.gui()` at the actual server start. Without this probe that
    `ModuleNotFoundError` is swallowed by the caller's `except Exception` and the
    user is left with a bare `Editor failed: No module named 'django'` and no fix.
    The README Quickstart already says `pip install figrecipe[editor]`, so this
    points there instead of the bare traceback.
    """
    try:
        import django  # noqa: F401  -- the editor's hard dep, absent from the extra-less install
    except ImportError as e:
        raise click.ClickException(
            "The graphical editor needs optional dependencies that are not installed.\n\n"
            "  pip install 'figrecipe[editor]'\n\n"
            "then try again."
        ) from e
    from .. import gui as fr_gui

    return fr_gui


def _resolve_source(
    source: Optional[str],
) -> Tuple[Optional[Path], Optional[Path]]:
    """Resolve a `source` CLI arg into (source_path, working_dir).

    A directory without `recipe.yaml` is treated as a working_dir browse
    root rather than a specific recipe — ported verbatim from figrecipe's
    original flat `start-gui` command.
    """
    if source is None:
        return None, None
    source_path = Path(source)
    working_dir = None
    if source_path.is_dir():
        recipe_yaml = source_path / "recipe.yaml"
        if not recipe_yaml.exists():
            working_dir = source_path
            source_path = None
    return source_path, working_dir


def _emit_json(payload: dict) -> None:
    import json as _json

    click.echo(_json.dumps(payload, indent=2))


@click.group("gui", cls=_DefaultGroup, default_cmd_name="open")
def gui():
    """Browser-based editor: open, serve, status, stop.

    Bare `figrecipe gui [SOURCE]` implicitly runs `gui open` (source
    optional; opens a blank figure when omitted).
    """


# =========================================================================
# gui serve — run the server in the foreground
# =========================================================================


@gui.command("serve")
@click.argument("source", type=click.Path(exists=True), required=False)
@click.option(
    "--port",
    type=click.IntRange(1, 65535),
    default=DEFAULT_PORT,
    help=f"Fixed server port, 1-65535 (default: {DEFAULT_PORT}).",
)
@click.option("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1).")
@click.option("--dry-run", is_flag=True, default=False, help="Print, don't launch.")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def gui_serve(source, port, host, dry_run, as_json):
    """Run the editor server in the foreground (Ctrl-C to stop).

    Binds exactly the requested port, and refuses to start when that port
    is taken or when an editor server is already running.

    SOURCE is the optional path to a .yaml recipe file or a directory.
    If not provided, creates a new blank figure.

    \b
    Example:
        $ figrecipe gui serve
        $ figrecipe gui serve figure.yaml --port 31297
    """
    as_json = json_requested(as_json)
    source_path, working_dir = _resolve_source(source)
    if working_dir is not None and not as_json:
        click.echo(f"Browsing directory: {working_dir}")
    if dry_run:
        payload = {
            "would_serve": True,
            "host": host,
            "port": port,
            "source": str(source_path) if source_path else None,
            "working_dir": str(working_dir) if working_dir else None,
        }
        if as_json:
            _emit_json(payload)
        else:
            click.echo(f"Would serve editor at http://{host}:{port}.")
        return 0

    current = _gui_runtime.status()
    if current.get("running"):
        click.echo(
            f"Error: editor already running at {current['url']} "
            f"(pid {current['pid']}).\n"
            "Open that URL, or stop it first: figrecipe gui stop -y",
            err=True,
        )
        # `return 1` would be silently discarded by Click's standalone mode
        # (see `gui_open`'s comment below) — raise explicitly.
        raise SystemExit(1)
    if not _port_is_free(host, port):
        holder = _port_holder(port)
        held_by = f"\nHeld by: {holder}" if holder else ""
        click.echo(
            f"Error: port {port} is already in use on {host}.{held_by}\n"
            "Rerun on another port (--port <other>), free the port, or stop a "
            "stray editor: figrecipe gui stop -y",
            err=True,
        )
        raise SystemExit(1)

    import os

    fr_gui = _ensure()

    _gui_runtime.write_state(
        os.getpid(),
        port,
        host,
        str(source_path)
        if source_path
        else (str(working_dir) if working_dir else None),
    )
    try:
        fr_gui(
            source_path,
            port=port,
            host=host,
            open_browser=False,
            desktop=False,
            working_dir=working_dir,
        )
    except Exception as e:
        raise click.ClickException(f"Editor failed: {e}") from e
    finally:
        _gui_runtime.clear_state()
    return 0


# =========================================================================
# gui open — ensure a server is running, then open the browser
# =========================================================================


def _autoserve(source: Optional[str], port: int, host: str) -> dict:
    """Spawn a detached `gui serve` and wait for its state file."""
    log_path = _gui_runtime.state_path().with_name("gui.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "figrecipe", "gui", "serve"]
    if source:
        cmd.append(str(source))
    cmd += ["--port", str(port), "--host", host]
    with open(log_path, "ab") as log:
        subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True)
    deadline = time.monotonic() + 30.0
    while time.monotonic() < deadline:
        current = _gui_runtime.status()
        if current.get("running"):
            return current
        time.sleep(0.3)
    return {"running": False, "log": str(log_path)}


@gui.command("open")
@click.argument("source", type=click.Path(exists=True), required=False)
@click.option(
    "--port",
    type=click.IntRange(1, 65535),
    default=DEFAULT_PORT,
    help=f"Fixed server port, 1-65535 (default: {DEFAULT_PORT}).",
)
@click.option("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1).")
@click.option("--no-browser", is_flag=True, default=False, help="Don't open browser.")
@click.option(
    "--desktop",
    is_flag=True,
    default=False,
    help="Launch as desktop window (requires pywebview).",
)
@click.option("--dry-run", is_flag=True, default=False, help="Print, don't launch.")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def gui_open(source, port, host, no_browser, desktop, dry_run, as_json):
    """Open the editor, auto-starting a background server when needed.

    SOURCE is the optional path to a .yaml recipe file or a directory.
    If not provided, creates a new blank figure.

    \b
    Example:
        $ figrecipe gui open
        $ figrecipe gui open figure.yaml --port 31297
        $ figrecipe gui open --desktop
    """
    as_json = json_requested(as_json)
    source_path, working_dir = _resolve_source(source)
    if working_dir is not None and not as_json:
        click.echo(f"Browsing directory: {working_dir}")
    if dry_run:
        payload = {
            "would_open": True,
            "host": host,
            "port": port,
            "desktop": desktop,
            "source": str(source_path) if source_path else None,
            "working_dir": str(working_dir) if working_dir else None,
        }
        if as_json:
            _emit_json(payload)
        else:
            click.echo(f"Would open editor at http://{host}:{port}.")
        return 0

    if desktop:
        # Desktop mode is synchronous/blocking by nature (its own window),
        # not a backgroundable server — run it directly, no state file.
        fr_gui = _ensure()

        try:
            fr_gui(
                source_path,
                port=port,
                host=host,
                open_browser=False,
                desktop=True,
                working_dir=working_dir,
            )
        except Exception as e:
            raise click.ClickException(f"Editor failed: {e}") from e
        return 0

    current = _gui_runtime.status()
    if not current.get("running"):
        # Probe the [editor] extra here, not just on the serve/desktop paths:
        # a bare `figrecipe gui` resolves to `gui open` and auto-serves a
        # subprocess. Without the probe, an extra-less install waits ~30s for
        # that subprocess (which cannot import django) and then only points at
        # its log. Raising before `_autoserve` makes the friendly message
        # appear immediately. (A server already running implies django is
        # present, so we skip the probe in that case.)
        _ensure()
        current = _autoserve(source, port, host)
        if not current.get("running"):
            click.echo(
                f"Error: server did not come up within 30s; see {current.get('log')}",
                err=True,
            )
            # `return 1` would be silently discarded by Click's standalone
            # mode (it only exits non-zero via ctx.exit(code)/SystemExit),
            # so raise explicitly to make the failure observable to scripts.
            raise SystemExit(1)
    elif source is not None:
        if working_dir is not None:
            # An explicit blank recipe bypasses the startup recipe redirect.
            recipe = ""
            folder = working_dir.resolve()
        else:
            target = source_path.resolve()
            if target.is_dir():
                target /= "recipe.yaml"
            recipe = target.as_posix()
            folder = target.parent
        query = urlencode({"recipe": recipe, "working_dir": folder.as_posix()})
        current = {**current, "source": source, "url": f"{current['url']}/?{query}"}
    url = current["url"]
    if not no_browser:
        webbrowser.open(url)
    if as_json:
        _emit_json(current)
    else:
        click.echo(f"Editor running at {url}.")
    return 0


# =========================================================================
# gui status / gui stop
# =========================================================================


@gui.command("status")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def gui_status(as_json):
    """Report whether the editor server is running.

    \b
    Example:
        $ figrecipe gui status
        $ figrecipe gui status --json
    """
    as_json = json_requested(as_json)
    current = _gui_runtime.status()
    if as_json:
        _emit_json(current)
    elif current.get("running"):
        click.echo(f"Running at {current['url']} (pid {current['pid']}).")
    else:
        click.echo("Not running.")
    return 0


@gui.command("stop")
@click.option("--dry-run", is_flag=True, default=False, help="Print, don't stop.")
@click.option(
    "--yes", "-y", is_flag=True, default=False, help="Stop without confirmation."
)
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit JSON.")
def gui_stop(dry_run, yes, as_json):
    """Stop the editor server started by `gui serve` / `gui open`.

    \b
    Example:
        $ figrecipe gui stop -y
        $ figrecipe gui stop --dry-run
    """
    as_json = json_requested(as_json)
    current = _gui_runtime.status()
    if not current.get("running"):
        if as_json:
            _emit_json({"stopped": False, "running": False})
        else:
            click.echo("Not running.")
        return 0
    if dry_run:
        would = {"would_stop": True, "pid": current["pid"], "url": current["url"]}
        if as_json:
            _emit_json(would)
        else:
            click.echo(f"Would stop {current['url']} (pid {current['pid']}).")
        return 0
    if not yes:
        click.echo(
            f"Refusing to stop {current['url']} (pid {current['pid']}) "
            "without --yes/-y.",
            err=True,
        )
        # `return 2` would be silently discarded by Click's standalone mode
        # (see `gui_open`'s comment above) — raise explicitly so scripts
        # checking `$?` actually observe the refusal.
        raise SystemExit(2)
    result = _gui_runtime.stop()
    if as_json:
        _emit_json(result)
    elif result.get("stopped"):
        click.echo(f"Stopped (pid {result['pid']}).")
    else:
        click.echo("Not running.")
    return 0


# =========================================================================
# start-gui — hidden warn-forward alias (one deprecation cycle)
# =========================================================================


@click.command("start-gui", hidden=True)
@click.argument("source", type=click.Path(exists=True), required=False)
@click.option("--port", type=click.IntRange(1, 65535), default=DEFAULT_PORT)
@click.option("--host", default="127.0.0.1")
@click.option("--no-browser", is_flag=True, default=False)
@click.option("--desktop", is_flag=True, default=False)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="[deprecated] kill existing process on port; use `gui stop -y` instead.",
)
@click.option("--dry-run", is_flag=True, default=False)
@click.option("-y", "--yes", is_flag=True, default=False)
@click.option("--json", "as_json", is_flag=True, default=False)
@click.pass_context
def start_gui(
    ctx, source, port, host, no_browser, desktop, force, dry_run, yes, as_json
):
    """Deprecated alias for `gui open`."""
    del yes  # accepted for back-compat only; `gui open` has no confirmation gate
    click.echo(
        "Warning: `start-gui` is deprecated; use `figrecipe gui open` instead.",
        err=True,
    )
    if force and not dry_run:
        if _kill_port(port):
            click.echo(f"Killed existing process on port {port}", err=True)
            time.sleep(0.5)
    return ctx.invoke(
        gui_open,
        source=source,
        port=port,
        host=host,
        no_browser=no_browser,
        desktop=desktop,
        dry_run=dry_run,
        as_json=as_json,
    )


# EOF
