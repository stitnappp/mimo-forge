
# 🤖 MiMo Forge

**Multi-Agent AI Software Engineering Platform powered by Xiaomi MiMo**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![MiMo v2.5](https://img.shields.io/badge/MiMo-v2.5-orange.svg)](https://mimo.xiaomi.com/)

---

## What is MiMo Forge?

MiMo Forge is an **AI-powered multi-agent system** that performs comprehensive software engineering analysis by orchestrating **6 specialized AI agents** in parallel. Built entirely on the **Xiaomi MiMo API**, it provides automated code review, security auditing, performance optimization, test generation, documentation, and architectural analysis — all in a single pipeline run.

Each pipeline run consumes **50,000–200,000+ tokens** across multiple parallel agent streams, making it an ideal showcase for high-throughput LLM API usage in real-world software engineering workflows.

### Why Multi-Agent?

Single-model code review hits context limits and misses issues across domains. MiMo Forge solves this with **specialized agents** that each focus on one aspect:

| Agent | Focus | Typical Tokens |
|-------|-------|---------------|
| 🏛️ **Architect** | System design, patterns, module coupling | 15K–30K |
| 🔍 **Reviewer** | Code quality, bugs, style, maintainability | 20K–50K |
| 🛡️ **Security** | Vulnerabilities, secrets, OWASP Top 10 | 15K–30K |
| 📝 **Documenter** | Docstrings, README, architecture docs | 15K–25K |
| 🧪 **Tester** | Test generation, coverage analysis | 20K–40K |
| ⚡ **Optimizer** | Performance bottlenecks, complexity | 15K–25K |

**Total per review: ~100K–200K tokens** across 12–18 API calls with long-chain reasoning.

---

## Architecture

```
                    ┌─────────────────────┐
                    │   CLI / GitHub CI    │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │  Pipeline            │
                    │  Orchestrator        │
                    │  (async, parallel)   │
                    └──────────┬──────────┘
                               │
          ┌────────┬───────┬───┴───┬────────┬────────┐
          ▼        ▼       ▼       ▼        ▼        ▼
      ┌───────┐┌───────┐┌─────┐┌──────┐┌───────┐┌──────┐
      │Archit-││Review-││Secu-││Docum-││Tester ││Optim-│
      │ect    ││er     ││rity ││enter ││       ││izer  │
      └───┬───┘└───┬───┘└──┬──┘└──┬───┘└───┬───┘└──┬───┘
          │        │       │      │        │       │
          └────────┴───────┴──────┴────────┴───────┘
                               │
                    ┌──────────▼──────────┐
                    │   Unified Report    │
                    │  (JSON + Markdown)  │
                    └─────────────────────┘
```

### Pipeline Flow

1. **Context Building** — Git diff analysis, file extraction, dependency mapping
2. **Parallel Agent Execution** — All 6 agents run concurrently (configurable)
3. **Result Aggregation** — Scores, findings, and recommendations merged
4. **Report Generation** — Rich terminal output + JSON/Markdown reports
5. **CI Integration** — Auto-post review as PR comment on GitHub

---

## Quick Start

### Installation

```bash
# Clone
git clone https://github.com/YOUR_USER/mimo-forge.git
cd mimo-forge

# Install
pip install -e .

# Set API key
export MIMO_API_KEY="your-xiaomi-mimo-api-key"
```

### Usage

```bash
# Review current changes vs main
mimo-forge review --base main --head HEAD

# Review specific branch
mimo-forge review --base main --head feature/auth --depth thorough

# Analyze entire codebase
mimo-forge analyze ./src

# Run only specific agents
mimo-forge review --agents reviewer,security,tester

# Save report
mimo-forge review --output report.json

# Initialize config
mimo-forge init
```

### Docker

```bash
docker compose up
```

### GitHub Actions

Add as a workflow in your repo — MiMo Forge automatically reviews every PR:

```yaml
# Already included in .github/workflows/review.yml
# Just add MIMO_API_KEY to your repo secrets
```

---

## Configuration

Create `mimo-forge.yaml` in your project root:

```yaml
api_key: ""  # Or set MIMO_API_KEY env var
base_url: "https://api.xiaomimimo.com/v1"
default_model: "mimo-v2.5-pro"

pipeline:
  max_concurrent_agents: 4
  review_depth: "thorough"  # quick | standard | thorough
  enable_security_scan: true
  enable_doc_generation: true
  enable_test_generation: true
  enable_perf_analysis: true

agents:
  architect:
    model: "mimo-v2.5-pro"
    temperature: 0.2
    max_tokens: 12000
  reviewer:
    model: "mimo-v2.5-pro"
    temperature: 0.1
    max_tokens: 16000
  # ... per-agent customization
```

---

## Token Consumption Profile

MiMo Forge is designed for **high-throughput API usage**. Here's what a typical run looks like:

| Scenario | Files | API Calls | Tokens | Time |
|----------|-------|-----------|--------|------|
| Small PR (5 files) | 5 | 8–10 | ~80K | ~30s |
| Medium PR (15 files) | 15 | 14–18 | ~150K | ~60s |
| Large PR (30+ files) | 30+ | 20–30 | ~300K | ~120s |
| Full repo analysis | 50+ | 30–40 | ~500K | ~180s |

At scale (CI/CD on every PR for a team of 20):
- **~50 PRs/day × 150K tokens = 7.5M tokens/day**
- **~225M tokens/month** for a mid-size team

---

## Project Structure

```
mimo-forge/
├── mimo_forge/
│   ├── agents/           # 6 specialized AI agents
│   │   ├── base.py       # Abstract base agent
│   │   ├── architect.py  # Architecture analysis
│   │   ├── reviewer.py   # Code review
│   │   ├── security.py   # Security scanning
│   │   ├── documenter.py # Documentation generation
│   │   ├── tester.py     # Test generation
│   │   └── optimizer.py  # Performance analysis
│   ├── api/
│   │   └── mimo_client.py  # MiMo API client w/ retry & tracking
│   ├── pipeline/
│   │   ├── orchestrator.py # Parallel agent coordination
│   │   └── report.py       # Report generation (JSON/MD)
│   ├── utils/
│   │   ├── git_utils.py    # Git diff & repo analysis
│   │   └── token_counter.py
│   ├── config.py           # Pydantic configuration
│   └── cli.py              # Typer CLI interface
├── tests/
├── .github/workflows/      # CI/CD integration
├── Dockerfile
├── docker-compose.yml
├── mimo-forge.yaml         # Default config
└── pyproject.toml
```

---

## Technical Highlights

- **Async-first architecture** — All agent calls use `httpx.AsyncClient` with `asyncio.gather` for true parallelism
- **Concurrency control** — `asyncio.Semaphore` limits parallel API calls to prevent rate limiting
- **Retry with backoff** — Exponential backoff on 429s with configurable max retries
- **Token tracking** — Real-time token consumption monitoring across all agents
- **Batch processing** — Large PRs are processed in batches to stay within context limits
- **Modular agents** — Each agent is independent; enable/disable via config
- **Rich terminal UI** — Progress indicators, colored output, summary tables via Rich
- **Type-safe config** — Pydantic v2 models with validation and defaults
- **Zero external services** — Only needs MiMo API; no database, no message queue

---

## Why This Matters

Most code review tools use a single LLM call. MiMo Forge demonstrates:

1. **Multi-agent orchestration** — 6 specialized agents with distinct expertise
2. **Long-chain reasoning** — Each agent performs deep analysis (8K–16K token outputs)
3. **Parallel execution** — Concurrent API calls maximize throughput
4. **Production-ready** — CI/CD integration, Docker, proper error handling
5. **Token-intensive** — Designed to consume 100K–500K tokens per analysis run

This is how AI should augment software engineering — not a single chat message, but a **coordinated team of AI specialists**.

---

## License

MIT

---

*Built with ❤️ using [Xiaomi MiMo](https://mimo.xiaomi.com/) API*
