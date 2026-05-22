"""MiMo Forge CLI — Multi-agent code intelligence from your terminal."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(
    name="mimo-forge",
    help="🤖 MiMo Forge — Multi-Agent AI Software Engineering Platform powered by Xiaomi MiMo",
    add_completion=False,
)
console = Console()


@app.command()
def review(
    base: str = typer.Option("main", help="Base branch to compare against"),
    head: str = typer.Option("HEAD", help="Head ref to analyze"),
    repo: str = typer.Option(".", help="Path to git repository"),
    agents: str = typer.Option(None, help="Comma-separated agent names (default: all)"),
    depth: str = typer.Option("thorough", help="Review depth: quick, standard, thorough"),
    output: str = typer.Option(None, help="Output JSON report path"),
    api_key: str = typer.Option(None, envvar="MIMO_API_KEY", help="MiMo API key"),
):
    """Run multi-agent code review on a git diff."""
    from mimo_forge.config import AppConfig, PipelineConfig
    from mimo_forge.pipeline.orchestrator import PipelineOrchestrator

    if not api_key:
        console.print("[red]Error: MIMO_API_KEY not set. Use --api-key or set env var.[/]")
        raise typer.Exit(1)

    config = AppConfig(
        api_key=api_key,
        pipeline=PipelineConfig(review_depth=depth),
    )

    agent_list = [a.strip() for a in agents.split(",")] if agents else None

    orchestrator = PipelineOrchestrator(config)
    result = asyncio.run(orchestrator.run(base=base, head=head, repo=repo, agents=agent_list))

    if output:
        Path(output).write_text(json.dumps(result.to_dict(), indent=2, default=str))
        console.print(f"\n📄 Report saved to {output}")

    asyncio.run(orchestrator.close())


@app.command()
def analyze(
    path: str = typer.Argument(".", help="Path to analyze"),
    output: str = typer.Option(None, help="Output JSON report path"),
    api_key: str = typer.Option(None, envvar="MIMO_API_KEY"),
):
    """Analyze an entire codebase (not just a diff)."""
    from mimo_forge.config import AppConfig
    from mimo_forge.pipeline.orchestrator import PipelineOrchestrator

    if not api_key:
        console.print("[red]Error: MIMO_API_KEY not set.[/]")
        raise typer.Exit(1)

    config = AppConfig(api_key=api_key)
    orchestrator = PipelineOrchestrator(config)

    # For full analysis, compare against empty tree
    result = asyncio.run(orchestrator.run(base="4b825dc642cb6eb9a060e54bf899d69f8e4f0c18", head="HEAD", repo=path))

    if output:
        Path(output).write_text(json.dumps(result.to_dict(), indent=2, default=str))
        console.print(f"\n📄 Report saved to {output}")

    asyncio.run(orchestrator.close())


@app.command()
def init(
    path: str = typer.Option(".", help="Project path"),
):
    """Initialize MiMo Forge configuration in the current project."""
    from mimo_forge.config import init_config

    config_path = init_config(f"{path}/mimo-forge.yaml")
    console.print(f"[green]✅ Created config at {config_path}[/]")
    console.print("Edit the file to customize agent settings, then run:")
    console.print("  [cyan]mimo-forge review --api-key YOUR_KEY[/]")


@app.command()
def agents():
    """List all available agents and their descriptions."""
    table = __import__("rich").table.Table(title="🤖 Available Agents")
    table.add_column("Agent", style="bold cyan")
    table.add_column("Description")
    table.add_column("Default Model")

    agent_info = [
        ("architect", "System design analysis & architecture review", "mimo-v2.5-pro"),
        ("reviewer", "Deep code quality analysis & bug detection", "mimo-v2.5-pro"),
        ("security", "Vulnerability scanning & security audit", "mimo-v2.5-pro"),
        ("documenter", "Auto-generate & review documentation", "mimo-v2.5-pro"),
        ("tester", "Test generation & coverage analysis", "mimo-v2.5-pro"),
        ("optimizer", "Performance analysis & optimization", "mimo-v2.5-pro"),
    ]

    for name, desc, model in agent_info:
        table.add_row(name, desc, model)

    console.print(table)


if __name__ == "__main__":
    app()
