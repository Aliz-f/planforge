# Technical documentation

Start with the [main README](../README.md) for installation, screenshots and a practical workflow. The following references explain the current product by responsibility, rather than development milestones.

| Guide | Purpose |
|---|---|
| [Requirements](REQUIREMENTS.md) | Product scope, functional capabilities and acceptance boundaries |
| [Agent reference](AGENT_REFERENCE.md) | Detailed eight-field agent specification, all tool contracts and examples |
| [Public release](PUBLIC_RELEASE.md) | History/privacy/license gates and optional demo release assets |
| [Architecture](ARCHITECTURE.md) | Component relationships, agent pattern, technology choices and tradeoffs |
| [Configuration](CONFIGURATION.md) | All application settings and validated defaults |
| [Contracts](CONTRACTS.md) | Candidate, result, tool and ownership boundaries |
| [HTTP API](WEB_API.md) | Versioned routes, commands, streams and security |
| [Data](DATA.md) | Project versions, journals, MCP and recovery |
| [Deployment](DEPLOYMENT.md) | Native and container operations |
| [Security](SECURITY.md) | Local trust boundary, unsafe content, secrets and failure policy |
| [Evaluation](EVALUATION.md) | Actual measured results, evidence and limitations |
| [Evaluation cases](EVALUATION_CASES.md) | Reproducible test inputs and proposed independent scoring method |
| [Demo samples](DEMO_SAMPLES.md) | Five real sample projects, normal/demo Docker modes, verified seed installation |
| [Git integration history](BRANCH_HISTORY.md) | History-preserving maintenance |
| [OpenAPI](openapi.json) | Machine-readable schema; used by generated TypeScript client |

Agent reference: [complete specification](../README.md#complete-agent-specification) and [per-agent tools](../README.md#tools-used-by-each-agent).

Component READMEs: [backend](../planforge/README.md), [API](../planforge/api/README.md), [frontend](../frontend/README.md), [prompts](../prompts/README.md), [knowledge](../knowledge_base/README.md), [source inventory](../knowledge_sources/README.md), [scripts](../scripts/README.md), [tests](../tests/README.md), [examples](../examples/README.md).

## Historical evidence

The earlier engineering notes, decision records, validation transcripts, handover and AI assistance log are no longer duplicated in the active documentation. They remain intact at the [immutable pre-cleanup documentation snapshot](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs). Use that snapshot, the [historical AI assistance record](https://github.com/Aliz-f/planforge/blob/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs/AI_USAGE.md) and the original PR records for exact historical decisions, detailed evidence and the required course AI-use declaration. The history is not a list of steps readers must repeat. Do not use the historical notes as current setup instructions. No Git history has been rewritten.

---

## How the guides fit together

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

| Reader | Suggested path |
|---|---|
| First-time user | Main README → deployment → UI guide |
| Developer | Architecture → agent reference → backend/API → tests |
| Evaluator | Requirements → evaluation → cases → original evidence |
| Release maintainer | Public release checklist → demo samples → deployment/security |

Historical links are for traceability, not setup requirements. Review the entire retained history, GitHub comments and logs before changing visibility; no historical privacy clearance is asserted by cleaning the current tree.

