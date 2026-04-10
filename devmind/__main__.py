#!/usr/bin/env python3
import sys
import re
from pathlib import Path

# Ensure the project root is on the path when run as an installed CLI

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.spinner import Spinner
from rich.live import Live
from prompt_toolkit import prompt as pt_prompt
from prompt_toolkit.history import InMemoryHistory

from devmind.config import load_config, save_config, is_configured, AVAILABLE_MODELS
from devmind.context import scan_project, detect_project_type, build_context
from devmind.model import stream_response, build_messages
from devmind.editor import show_and_apply_actions

console = Console()
BANNER = """
██████╗ ███████╗██╗   ██╗███╗   ███╗██╗███╗   ██╗██████╗ 
██╔══██╗██╔════╝██║   ██║████╗ ████║██║████╗  ██║██╔══██╗
██║  ██║█████╗  ██║   ██║██╔████╔██║██║██╔██╗ ██║██║  ██║
██║  ██║██╔══╝  ╚██╗ ██╔╝██║╚██╔╝██║██║██║╚██╗██║██║  ██║
██████╔╝███████╗ ╚████╔╝ ██║ ╚═╝ ██║██║██║ ╚████║██████╔╝
╚═════╝ ╚══════╝  ╚═══╝  ╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═════╝ 
"""


def setup():
    """First-time setup wizard."""
    console.print(Panel(BANNER.strip(), style="bold cyan", padding=(0, 2)))
    console.print("\n[bold]Welcome to DevMind![/bold] Let's get you set up.\n")
    console.print("You need a [bold cyan]free OpenRouter API key[/bold cyan].")
    console.print("Get one at: [underline]https://openrouter.ai/keys[/underline]\n")

    api_key = Prompt.ask("[bold]Paste your OpenRouter API key[/bold]").strip()
    if not api_key:
        console.print("[red]No key entered. Exiting.[/red]")
        sys.exit(1)

    console.print("\n[bold]Choose your default model:[/bold]")
    for i, (model_id, label) in enumerate(AVAILABLE_MODELS, 1):
        console.print(f"  [cyan]{i}[/cyan]. {label}")

    choice = Prompt.ask("\nEnter number", default="1")
    try:
        idx = int(choice) - 1
        model = AVAILABLE_MODELS[idx][0]
    except (ValueError, IndexError):
        model = AVAILABLE_MODELS[0][0]

    cfg = load_config()
    cfg["api_key"] = api_key
    cfg["model"] = model
    save_config(cfg)

    console.print(f"\n[green]✓ Config saved![/green] Using model: [cyan]{model}[/cyan]")
    console.print("Run [bold]devmind[/bold] again inside any project folder to start.\n")


def strip_edit_blocks(text: str) -> str:
    """Remove raw edit block markers from display text."""
    text = re.sub(r"<<<EDIT>>>.*?<<<END>>>", "", text, flags=re.DOTALL)
    text = re.sub(r"<<<NEWFILE>>>.*?<<<END>>>", "", text, flags=re.DOTALL)
    return text.strip()


def render_response(full_response: str):
    """Render the final response with syntax highlighting."""
    display = strip_edit_blocks(full_response)
    if display:
        # Detect code blocks and render with markdown
        console.print("\n")
        console.print(Markdown(display))


def chat_loop(root: Path):
    """Main interactive chat loop."""
    cfg = load_config()

    # Scan project on startup
    with console.status("[bold cyan]Scanning project...[/bold cyan]"):
        files = scan_project(root)
        project_type = detect_project_type(files)

    console.print(Panel(BANNER.strip(), style="bold cyan", padding=(0, 2)))
    console.print(
        f"[bold green]✓ Ready[/bold green]  "
        f"[dim]│[/dim]  "
        f"[cyan]{project_type}[/cyan] project  "
        f"[dim]│[/dim]  "
        f"[dim]{len(files)} files indexed[/dim]  "
        f"[dim]│[/dim]  "
        f"[dim]model: {cfg['model'].split('/')[-1]}[/dim]"
    )
    console.print("[dim]Commands: 'exit' to quit  •  'model' to switch model  •  'scan' to rescan[/dim]\n")

    history = InMemoryHistory()
    conversation_history = []  # OpenAI-format message history

    while True:
        try:
            user_input = pt_prompt("You ❯ ", history=history).strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye![/dim]")
            break

        if not user_input:
            continue

        # Built-in commands
        if user_input.lower() == "exit":
            console.print("[dim]Goodbye![/dim]")
            break

        if user_input.lower() == "scan":
            with console.status("[bold cyan]Rescanning project...[/bold cyan]"):
                files = scan_project(root)
                project_type = detect_project_type(files)
            console.print(f"[green]✓ Rescanned — {len(files)} files[/green]\n")
            continue

        if user_input.lower() == "model":
            console.print("\n[bold]Available models:[/bold]")
            for i, (model_id, label) in enumerate(AVAILABLE_MODELS, 1):
                current = " [green]← current[/green]" if model_id == cfg["model"] else ""
                console.print(f"  [cyan]{i}[/cyan]. {label}{current}")
            choice = Prompt.ask("Choose", default="1")
            try:
                idx = int(choice) - 1
                cfg["model"] = AVAILABLE_MODELS[idx][0]
                save_config(cfg)
                console.print(f"[green]✓ Switched to {cfg['model']}[/green]\n")
            except (ValueError, IndexError):
                console.print("[red]Invalid choice[/red]\n")
            continue

        # Build context from project files
        context = build_context(user_input, files, root)
        messages = build_messages(conversation_history, user_input, context)

        # Stream the response
        console.print()
        full_response = ""

        try:
            with Live(Text("DevMind is thinking...", style="dim cyan"), console=console, refresh_per_second=10) as live:
                for token in stream_response(messages):
                    full_response += token

        except Exception as e:
            import httpx
            if isinstance(e, httpx.HTTPError):
                console.print(f"[red]HTTP error: {e}[/red]\n")
            else:
                console.print(f"[red]Error: {e}[/red]\n")
            continue

        # Render final formatted response
        render_response(full_response)

        # Handle any file edits
        show_and_apply_actions(full_response, root)

        # Add to conversation history
        conversation_history.append({"role": "user", "content": user_input})
        conversation_history.append({"role": "assistant", "content": full_response})

        console.print()


def main():
    args = sys.argv[1:]

    if "init" in args or not is_configured():
        setup()
        return

    root = Path.cwd()
    chat_loop(root)


if __name__ == "__main__":
    main()