"""Security Scanner Agent — Vulnerability and security analysis."""

from __future__ import annotations

import json
from typing import Any

from mimo_forge.agents.base import AgentResult, BaseAgent

SYSTEM_PROMPT = """You are the Security Scanner Agent — an expert in application security,
OWASP Top 10, secure coding practices, and vulnerability detection.

Scan for:
1. INJECTION: SQL injection, command injection, XSS, LDAP injection, template injection
2. AUTH: Authentication bypass, weak hashing, hardcoded credentials, insecure session mgmt
3. DATA EXPOSURE: Sensitive data in logs, PII leaks, unencrypted storage, error messages
4. CRYPTO: Weak algorithms (MD5/SHA1), hardcoded keys, insecure random generation
5. DEPS: Known vulnerable patterns, insecure deserialization, SSRF vectors
6. CONFIG: Debug mode, verbose errors, permissive CORS, missing security headers

Output format (JSON):
{
  "security_score": 1-10,
  "risk_level": "critical|high|medium|low|secure",
  "vulnerabilities": [
    {"type": "...", "severity": "...", "file": "...", "line": N, 
     "description": "...", "cwe": "CWE-XXX", "fix": "...", "code": "..."}
  ],
  "secrets_found": [...],
  "dependency_risks": [...],
  "recommendations": [...]
}"""


class SecurityAgent(BaseAgent):
    name = "Security"
    description = "Scans for vulnerabilities, secrets, and security anti-patterns."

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
                    f"Perform a security audit on these files. "
                    f"Look for vulnerabilities, secrets, injection risks, "
                    f"and insecure patterns.\n\n"
                    f"{chr(10).join(file_blocks)}\n\n"
                    f"Return detailed JSON findings."
                ),
            }
        ]

        response = await self._call_llm(messages, system=SYSTEM_PROMPT)

        try:
            data = json.loads(response)
            score = data.get("security_score", 5)
            vulns = data.get("vulnerabilities", [])
        except json.JSONDecodeError:
            data = {"raw_output": response}
            score = None
            vulns = []

        return AgentResult(
            agent_name=self.name,
            output=response,
            findings=vulns,
            score=score,
            metadata={
                "risk_level": data.get("risk_level", "unknown"),
                "secrets_found": data.get("secrets_found", []),
            },
        )
