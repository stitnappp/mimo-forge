"""Test Generator Agent — Automated test generation and coverage analysis."""

from __future__ import annotations

import json
from typing import Any

from mimo_forge.agents.base import AgentResult, BaseAgent

SYSTEM_PROMPT = """You are the Test Generator Agent — an expert in test-driven development
and automated test generation.

Your tasks:
1. ANALYZE: Identify all testable units (functions, methods, classes, edge cases)
2. GENERATE: Write comprehensive test suites including:
   - Unit tests for each function/method
   - Edge cases (null, empty, boundary values, type errors)
   - Integration tests for component interactions
   - Error/failure path tests
3. COVERAGE: Estimate coverage gaps and suggest additional test scenarios
4. QUALITY: Ensure tests are isolated, deterministic, and well-structured

Test style: pytest with clear naming (test_<unit>_<scenario>_<expected>).
Use fixtures, parametrize, and mocks where appropriate.

Output format (JSON):
{
  "test_quality_score": 1-10,
  "generated_tests": {
    "filename.py": "full test code here"
  },
  "test_plan": [
    {"file": "...", "function": "...", "tests": [...], "edge_cases": [...]}
  ],
  "coverage_estimate": {
    "current_pct": N,
    "potential_pct": N,
    "gaps": [...]
  },
  "integration_tests_needed": [...]
}"""


class TesterAgent(BaseAgent):
    name = "Tester"
    description = "Generates comprehensive test suites and analyzes test coverage."

    async def execute(self, context: dict[str, Any]) -> AgentResult:
        files = context.get("files", [])
        existing_tests = context.get("existing_tests", "")

        file_blocks = []
        for f in files:
            if "test" in f["path"].lower():
                continue
            file_blocks.append(
                f"### {f['path']}\n```python\n{f.get('content', '')[:12000]}\n```"
            )

        messages = [
            {
                "role": "user",
                "content": (
                    f"Generate comprehensive tests for these source files.\n\n"
                    f"## Source Files\n{chr(10).join(file_blocks)}\n\n"
                    f"## Existing Tests (for reference)\n```\n{existing_tests[:5000]}\n```\n\n"
                    f"Generate pytest-based test suites. Return JSON."
                ),
            }
        ]

        response = await self._call_llm(messages, system=SYSTEM_PROMPT)

        try:
            data = json.loads(response)
            score = data.get("test_quality_score", 5)
        except json.JSONDecodeError:
            data = {"raw_output": response}
            score = None

        return AgentResult(
            agent_name=self.name,
            output=response,
            findings=data.get("test_plan", []),
            score=score,
            metadata={
                "generated_tests": list(data.get("generated_tests", {}).keys()),
                "coverage": data.get("coverage_estimate", {}),
            },
        )
