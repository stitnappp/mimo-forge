"""Report generator — produces Markdown and HTML reports from pipeline results."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SEVERITY_EMOJI = {
    "critical": "🔴",
    "high": "🟠",
    "medium": "🟡",
    "low": "🔵",
    "nitpick": "⚪",
}


def generate_markdown_report(result: dict) -> str:
    """Generate a detailed Markdown report from pipeline results."""
    lines = [
        "# 🤖 MiMo Forge Analysis Report",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        f"## Overall Score: {result['overall_score']}/10",
        "",
        f"- **Files analyzed:** {result['files_analyzed']}",
        f"- **Total tokens used:** {result['total_tokens']:,}",
        f"- **Analysis time:** {result['total_time_ms']/1000:.1f}s",
        "",
    ]

    # Agent details
    for name, agent_data in result.get("agents", {}).items():
        lines.append(f"## {name.title()} Agent")
        lines.append(f"Score: {agent_data.get('score', '—')}/10")
        lines.append("")

        findings = agent_data.get("findings", [])
        if findings:
            lines.append("### Findings")
            for f in findings[:20]:
                if isinstance(f, dict):
                    sev = f.get("severity", "info")
                    emoji = SEVERITY_EMOJI.get(sev, "ℹ️")
                    file_ref = f.get("file", "")
                    line_ref = f" (L{f['line']})" if "line" in f else ""
                    issue = f.get("issue", f.get("description", str(f)))[:200]
                    lines.append(f"- {emoji} **{sev}** `{file_ref}{line_ref}` — {issue}")
            lines.append("")

        meta = agent_data.get("metadata", {})
        if meta:
            interesting = {k: v for k, v in meta.items() if v and k not in ("generated_docs",)}
            if interesting:
                lines.append("### Details")
                for k, v in interesting.items():
                    lines.append(f"- **{k}:** {v}")
                lines.append("")

    # Recommendations
    recs = result.get("recommendations", [])
    if recs:
        lines.append("## 🎯 Top Recommendations")
        for i, rec in enumerate(recs[:10], 1):
            lines.append(f"{i}. {rec}")
        lines.append("")

    lines.append("---")
    lines.append("*Powered by [MiMo Forge](https://github.com/mimo-forge) — "
                  "Multi-Agent AI Software Engineering Platform*")

    return "\n".join(lines)


def save_report(result: dict, output_dir: str = ".mimo-forge/reports") -> Path:
    """Save report in multiple formats."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # JSON
    json_path = out / f"report_{timestamp}.json"
    json_path.write_text(json.dumps(result, indent=2, default=str))

    # Markdown
    md_path = out / f"report_{timestamp}.md"
    md_path.write_text(generate_markdown_report(result))

    return md_path
