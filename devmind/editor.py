import re
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.syntax import Syntax
from rich.panel import Panel
from rich.prompt import Confirm

console = Console()


def parse_edits(response: str) -> list[dict]:
    """Extract all EDIT and NEWFILE blocks from model response."""
    actions = []

    # Flexible delimiters: model sometimes outputs <<< or <<<< or missing a >
    EDIT    = r"<{2,4}EDIT>{2,4}"
    NEWFILE = r"<{2,4}NEWFILE>{2,4}"
    DIFF    = r"<{2,4}DIFF>{2,4}"
    CONTENT = r"<{2,4}CONTENT>{2,4}"
    END     = r"<{2,4}END>{2,4}"

    edit_pattern = re.compile(
        EDIT + r"\s*FILE:\s*(.+?)\s*" + DIFF + r"(.*?)" + END, re.DOTALL
    )
    for match in edit_pattern.finditer(response):
        filepath = match.group(1).splitlines()[0].strip()
        diff = match.group(2).strip()
        if filepath:
            actions.append({"type": "edit", "file": filepath, "diff": diff})

    new_pattern = re.compile(
        NEWFILE + r"\s*FILE:\s*(.+?)\s*" + CONTENT + r"(.*?)" + END, re.DOTALL
    )
    for match in new_pattern.finditer(response):
        filepath = match.group(1).splitlines()[0].strip()
        content = match.group(2).strip()
        if filepath:
            actions.append({"type": "newfile", "file": filepath, "content": content})

    return actions


def apply_diff(filepath: str, diff: str, root: Path) -> bool:
    """Apply a simple +/- diff to a file."""
    fpath = root / filepath
    if not fpath.exists():
        console.print(f"[red]File not found: {filepath}[/red]")
        return False

    original = fpath.read_text(encoding="utf-8")
    lines = original.splitlines()
    result = list(lines)

    removals = []
    additions = []

    for line in diff.splitlines():
        if line.startswith("- "):
            removals.append(line[2:])
        elif line.startswith("+ "):
            additions.append(line[2:])

    # Try to find and replace the removal block with the addition block
    if not removals:
        # Pure addition — append to file
        result.extend(additions)
    else:
        # Find the removal block in file
        removal_str = "\n".join(removals)
        original_stripped = "\n".join(lines)

        if removal_str in original_stripped:
            addition_str = "\n".join(additions)
            new_content = original_stripped.replace(removal_str, addition_str, 1)
            fpath.write_text(new_content, encoding="utf-8")
            return True
        else:
            console.print("[yellow]Could not automatically locate the lines to replace.[/yellow]")
            console.print("[yellow]Please apply the change manually.[/yellow]")
            return False

    fpath.write_text("\n".join(result), encoding="utf-8")
    return True


def show_and_apply_actions(response: str, root: Path):
    """Parse model response, show diffs, and apply on confirmation."""
    actions = parse_edits(response)
    if not actions:
        return

    for action in actions:
        if action["type"] == "edit":
            console.print(Panel(
                Syntax(action["diff"], "diff", theme="monokai"),
                title=f"[bold yellow]Proposed Edit → {action['file']}[/bold yellow]",
                border_style="yellow"
            ))
            if Confirm.ask("[bold]Apply this change?[/bold]"):
                success = apply_diff(action["file"], action["diff"], root)
                if success:
                    console.print(f"[green]✓ Applied changes to {action['file']}[/green]")
                else:
                    console.print(f"[red]✗ Failed to apply changes to {action['file']}[/red]")

        elif action["type"] == "newfile":
            fpath = root / action["file"]
            ext = fpath.suffix.lstrip(".") or "text"
            console.print(Panel(
                Syntax(action["content"], ext, theme="monokai"),
                title=f"[bold cyan]New File → {action['file']}[/bold cyan]",
                border_style="cyan"
            ))
            if Confirm.ask("[bold]Create this file?[/bold]"):
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(action["content"], encoding="utf-8")
                console.print(f"[green]✓ Created {action['file']}[/green]")