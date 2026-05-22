"""Pipeline Orchestrator — Coordinates all agents in parallel pipelines."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from mimo_forge.agents.architect import ArchitectAgent
from mimo_forge.agents.base import AgentResult
from mimo_forge.agents.documenter import DocumenterAgent
from mimo_forge.agents.optimizer import OptimizerAgent
from mimo_forge.agents.reviewer import ReviewerAgent
from mimo_forge.agents.security import SecurityAgent
from mimo_forge.agents.tester import TesterAgent
from mimo_forge.api.mimo_client import MiMoClient, MiMoConfig
from mimo_forge.config import AppConfig
from mimo_forge.utils.git_utils import FileChange, PRContext, get_changed_files, get_diff, read_file_content
from mimo_forge.utils.token_counter import format_token_report

console = Console()


@dataclass
class PipelineResult:
    """Aggregated result from all agents."""
    pr_context: PRContext
    agent_results: dict[str, AgentResult]
    overall_score: float
    total_tokens: int
    total_time_ms: float
    recommendations: list[str]

    def to_dict(self) -> dict:
        return {
            "overall_score": self.overall_score,
            "total_tokens": self.total_tokens,
            "total_time_ms": self.total_time_ms,
            "files_analyzed": len(self.pr_context.files),
            "agents": {k: v.to_dict() for k, v in self.agent_results.items()},
            "recommendations": self.recommendations,
        }


class PipelineOrchestrator:
    """Coordinates multiple specialized agents for comprehensive code analysis."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.client = MiMoClient(
            MiMoConfig(
                api_key=config.api_key,
                base_url=config.base_url,
                model=config.default_model,
            )
        )
        self._agents = {
            "architect": ArchitectAgent(self.client, config.get_agent_config("architect")),
            "reviewer": ReviewerAgent(self.client, config.get_agent_config("reviewer")),
            "security": SecurityAgent(self.client, config.get_agent_config("security")),
            "documenter": DocumenterAgent(self.client, config.get_agent_config("documenter")),
            "tester": TesterAgent(self.client, config.get_agent_config("tester")),
            "optimizer": OptimizerAgent(self.client, config.get_agent_config("optimizer")),
        }

    def _build_context(
        self, base: str, head: str, repo: str
    ) -> dict[str, Any]:
        """Build the shared context for all agents."""
        diff = get_diff(base, head, repo)
        changed = get_changed_files(base, head, repo)

        files = []
        for path in changed:
            content = read_file_content(path, repo)
            files.append({
                "path": path,
                "content": content,
                "status": "modified",
                "additions": content.count("\n"),
                "deletions": 0,
            })

        readme = read_file_content("README.md", repo)
        existing_tests = ""
        test_files = [f for f in changed if "test" in f.lower()]
        for tf in test_files:
            existing_tests += read_file_content(tf, repo) + "\n"

        return {
            "diff": diff,
            "files": files,
            "readme": readme,
            "existing_tests": existing_tests,
            "depth": self.config.pipeline.review_depth,
        }

    async def run(
        self,
        base: str = "main",
        head: str = "HEAD",
        repo: str = ".",
        agents: list[str] | None = None,
    ) -> PipelineResult:
        """Run the full analysis pipeline."""
        start_time = time.monotonic()

        console.print("\n")
        console.print(
            Panel(
                "[bold cyan]MiMo Forge — Multi-Agent Code Intelligence[/bold cyan]\n"
                f"Base: {base} → Head: {head} | Repo: {repo}",
                border_style="cyan",
            )
        )

        # Build context
        with console.status("[bold green]Analyzing repository..."):
            context = self._build_context(base, head, repo)

        pr_context = PRContext(
            title=f"Analysis: {base}...{head}",
            description="",
            base_branch=base,
            head_branch=head,
            files=[
                FileChange(
                    path=f["path"],
                    additions=f["additions"],
                    deletions=f["deletions"],
                    status=f["status"],
                    diff="",
                    content=f["content"],
                )
                for f in context["files"]
            ],
            total_additions=sum(f["additions"] for f in context["files"]),
            total_deletions=sum(f["deletions"] for f in context["files"]),
            repo_root=Path(repo),
        )

        console.print(f"\n📁 Files to analyze: {len(context['files'])}")
        console.print(f"📊 Total lines: +{pr_context.total_additions}")

        # Select agents
        active_agents = {
            k: v for k, v in self._agents.items()
            if agents is None or k in agents
        }

        # Filter by pipeline config
        if not self.config.pipeline.enable_security_scan:
            active_agents.pop("security", None)
        if not self.config.pipeline.enable_doc_generation:
            active_agents.pop("documenter", None)
        if not self.config.pipeline.enable_test_generation:
            active_agents.pop("tester", None)
        if not self.config.pipeline.enable_perf_analysis:
            active_agents.pop("optimizer", None)

        # Run agents with concurrency control
        semaphore = asyncio.Semaphore(self.config.pipeline.max_concurrent_agents)
        results: dict[str, AgentResult] = {}

        async def run_agent(name: str, agent):
            async with semaphore:
                with console.status(f"[bold yellow]🤖 {name} agent working..."):
                    try:
                        result = await agent.execute(context)
                        results[name] = result
                        score_str = f"Score: {result.score}/10" if result.score else "Done"
                        console.print(f"  ✅ [green]{name}[/green] — {score_str}")
                    except Exception as e:
                        console.print(f"  ❌ [red]{name}[/red] — Error: {e}")
                        results[name] = AgentResult(
                            agent_name=name, output=f"Error: {e}", score=0
                        )

        console.print("\n🚀 Launching agents...\n")
        tasks = [run_agent(name, agent) for name, agent in active_agents.items()]
        await asyncio.gather(*tasks)

        # Aggregate results
        scores = [r.score for r in results.values() if r.score is not None]
        overall = sum(scores) / max(len(scores), 1)
        total_tokens = self.client.usage.total_tokens
        elapsed = (time.monotonic() - start_time) * 1000

        # Collect top recommendations
        recommendations = []
        for r in results.values():
            for f in r.findings[:3]:
                if isinstance(f, dict):
                    fix = f.get("fix") or f.get("suggestion") or f.get("description", "")
                    if fix:
                        recommendations.append(f"[{r.agent_name}] {fix[:200]}")

        result = PipelineResult(
            pr_context=pr_context,
            agent_results=results,
            overall_score=round(overall, 1),
            total_tokens=total_tokens,
            total_time_ms=elapsed,
            recommendations=recommendations[:15],
        )

        self._print_summary(result)
        return result

    def _print_summary(self, result: PipelineResult) -> None:
        """Print a rich summary table."""
        console.print("\n")

        table = Table(title="📋 Analysis Summary", border_style="cyan")
        table.add_column("Agent", style="bold")
        table.add_column("Score", justify="center")
        table.add_column("Findings", justify="center")
        table.add_column("Status")

        for name, ar in result.agent_results.items():
            score = f"{ar.score}/10" if ar.score else "—"
            findings = str(len(ar.findings))
            status = "✅" if (ar.score or 0) >= 7 else "⚠️" if (ar.score or 0) >= 5 else "❌"
            table.add_row(name, score, findings, status)

        console.print(table)

        # Overall panel
        color = "green" if result.overall_score >= 7 else "yellow" if result.overall_score >= 5 else "red"
        console.print(
            Panel(
                f"[bold {color}]Overall Score: {result.overall_score}/10[/]\n"
                f"Total Tokens: {result.total_tokens:,} | "
                f"Time: {result.total_time_ms/1000:.1f}s | "
                f"Files: {len(result.pr_context.files)}",
                title="🏆 Result",
                border_style=color,
            )
        )

        if result.recommendations:
            console.print("\n[bold]Top Recommendations:[/]")
            for i, rec in enumerate(result.recommendations[:5], 1):
                console.print(f"  {i}. {rec}")

        # Token report
        console.print(format_token_report(self.client.usage.to_dict()))

    async def close(self) -> None:
        await self.client.close()
