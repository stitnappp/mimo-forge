"""Performance Optimizer Agent — Performance analysis and optimization suggestions."""

from __future__ import annotations

import json
from typing import Any

from mimo_forge.agents.base import AgentResult, BaseAgent

SYSTEM_PROMPT = """You are the Performance Optimizer Agent — an expert in software performance
analysis, profiling, and optimization.

Analyze for:
1. TIME COMPLEXITY: Identify O(n²+) algorithms, suggest optimal alternatives
2. SPACE COMPLEXITY: Memory leaks, unnecessary copies, large allocations
3. I/O PATTERNS: Blocking calls, N+1 queries, missing batch operations
4. CACHING: Opportunities for memoization, LRU cache, computed property caching
5. CONCURRENCY: Async/await patterns, parallel execution opportunities, thread safety
6. ALGORITHMS: Suboptimal sorting, searching, or data structure choices

For each finding:
- Estimated impact (high/medium/low)
- Before/after code snippets
- Benchmark expectations

Output format (JSON):
{
  "performance_score": 1-10,
  "bottlenecks": [
    {"file": "...", "line": N, "type": "...", "severity": "...",
     "current_complexity": "O(...)", "optimal_complexity": "O(...)",
     "description": "...", "fix": "...", "code_before": "...", "code_after": "..."}
  ],
  "caching_opportunities": [...],
  "async_opportunities": [...],
  "memory_issues": [...],
  "estimated_improvement": "X% faster / Y% less memory"
}"""


class OptimizerAgent(BaseAgent):
    name = "Optimizer"
    description = "Identifies performance bottlenecks and suggests optimizations."

    async def execute(self, context: dict[str, Any]) -> AgentResult:
        files = context.get("files", [])

        file_blocks = []
        for f in files:
            file_blocks.append(
                f"### {f['path']}\n```\n{f.get('content', '')[:12000]}\n```"
            )

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze these files for performance issues and optimization opportunities.\n\n"
                    f"{chr(10).join(file_blocks)}\n\n"
                    f"Provide detailed performance analysis. Return JSON."
                ),
            }
        ]

        response = await self._call_llm(messages, system=SYSTEM_PROMPT)

        try:
            data = json.loads(response)
            score = data.get("performance_score", 5)
        except json.JSONDecodeError:
            data = {"raw_output": response}
            score = None

        return AgentResult(
            agent_name=self.name,
            output=response,
            findings=data.get("bottlenecks", []),
            score=score,
            metadata={
                "caching_opportunities": data.get("caching_opportunities", []),
                "async_opportunities": data.get("async_opportunities", []),
                "estimated_improvement": data.get("estimated_improvement", ""),
            },
        )
