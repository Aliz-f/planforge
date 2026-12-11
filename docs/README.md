# Technical documentation — guide to the repository

Start with the [main README](../README.md) to install and use PlanForge. These guides describe the product's current architecture, technology, behavior and limitations. They are organized by responsibility instead of development milestones.

[Home](../README.md) · [Component guides](../README.md#documentation-map)

**Contents**

- [1. Documentation overview](#section-1)
  - [1.1. Suggested reading paths](#section-1-1)
- [2. User and deployment guides](#section-2)
- [3. Architecture and developer guides](#section-3)
- [4. Evaluation and release guides](#section-4)
- [5. Component README files](#section-5)
- [6. Historical evidence and release review](#section-6)

---

<a name="section-1"></a>
<a name="how-the-guides-fit-together"></a>

## 1. Documentation overview

~~~mermaid
flowchart TD
    R["Main README: use the product"] --> A["Architecture + agent reference"]
    R --> D["Deployment + configuration + samples"]
    A --> C["Contracts + HTTP API + data"]
    C --> S["Security"]
    A --> E["Evaluation + cases"]
    D --> P["Public release checklist"]
    S --> P
    E --> P
~~~

<a name="section-1-1"></a>

### 1.1. Suggested reading paths

| Reader | Suggested path |
|---|---|
| First-time user | Main README → deployment → UI guide |
| Developer | Architecture → agent reference → backend/API → tests |
| Evaluator | Requirements → evaluation → cases → original evidence |
| Release maintainer | Public release checklist → demo samples → deployment/security |

Historical links are for traceability, not setup requirements. Review the entire retained history, GitHub comments and logs before changing visibility; no historical privacy clearance is asserted by cleaning the current tree.

---

<a name="section-2"></a>

## 2. User and deployment guides

| Guide | What it explains |
|---|---|
| [Requirements](REQUIREMENTS.md) | Product scope, functional capabilities and acceptance boundaries |
| [Configuration](CONFIGURATION.md) | Settings, types, defaults and execution limits |
| [Deployment](DEPLOYMENT.md) | Native and Docker startup, storage and troubleshooting |
| [Demo samples](DEMO_SAMPLES.md) | Five recorded sample projects, normal/demo modes and verified seed setup |
| [Frontend](../frontend/README.md) | Screen-by-screen illustrated user guide |

---

<a name="section-3"></a>

## 3. Architecture and developer guides

| Guide | What it explains |
|---|---|
| [Architecture](ARCHITECTURE.md) | Component relationships, agent pattern, technology and design tradeoffs |
| [Agent reference](AGENT_REFERENCE.md) | All eight specification fields, every tool, examples and guardrails |
| [Contracts](CONTRACTS.md) | Candidate, result, tool and ownership boundaries |
| [HTTP API](WEB_API.md) | Versioned routes, commands, streams and local security |
| [OpenAPI](openapi.json) | Machine-readable schema used by TypeScript client generation |
| [Data](DATA.md) | Project versions, journals, MCP and recovery |
| [Security](SECURITY.md) | Local trust boundary, untrusted content, secrets and failure policy |

---

<a name="section-4"></a>

## 4. Evaluation and release guides

| Guide | What it explains |
|---|---|
| [Evaluation](EVALUATION.md) | Measured results, historical evidence and limitations |
| [Evaluation cases](EVALUATION_CASES.md) | Reproducible test inputs and independent scoring method |
| [Public release](PUBLIC_RELEASE.md) | Privacy, history, licensing and optional sample release assets |
| [Git integration history](BRANCH_HISTORY.md) | History-preserving maintenance |

The [complete agent specification](../README.md#complete-agent-specification) and [per-agent tools](../README.md#tools-used-by-each-agent) also appear in the main README.

---

<a name="section-5"></a>

## 5. Component README files

| Component | Guide |
|---|---|
| Python backend | [planforge](../planforge/README.md) |
| Local API | [planforge/api](../planforge/api/README.md) |
| Browser interface | [frontend](../frontend/README.md) |
| Agent instructions | [prompts](../prompts/README.md) |
| Local RAG | [knowledge_base](../knowledge_base/README.md) |
| External sources | [knowledge_sources](../knowledge_sources/README.md) |
| Maintenance scripts | [scripts](../scripts/README.md) |
| Tests | [tests](../tests/README.md) |
| Usage examples | [examples](../examples/README.md) |
| Design illustrations | [images](images/README.md) |

---

<a name="section-6"></a>
<a name="historical-evidence"></a>

## 6. Historical evidence and release review

The earlier engineering notes, decision records, validation transcripts, handover and AI assistance log are no longer duplicated in the active documentation. They remain intact at the [immutable pre-cleanup documentation snapshot](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs). Use that snapshot, the [historical AI assistance record](https://github.com/Aliz-f/planforge/blob/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs/AI_USAGE.md) and the original PR records for exact historical decisions, detailed evidence and the required course AI-use declaration. The history is not a list of steps readers must repeat. Do not use the historical notes as current setup instructions. No Git history has been rewritten.
