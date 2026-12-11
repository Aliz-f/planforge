# Figma illustrations — UI documentation assets

The PNG files are direct exports of the original PlanForge design frames, file key 1S8Q8q1ivYX6TQUTZ0x01y. Each frame uses synthetic design data; these images document intended UI interaction, not measured application output or live screenshots. Original visible design labels are preserved.

[Home](../../README.md) · [Frontend guide](../../frontend/README.md) · [Documentation](../README.md)

**Contents**

- [1. Technology and asset design](#section-1)
- [2. Image inventory](#section-2)
- [3. UI walkthrough and interpretation](#section-3)
  - [3.1. What each image demonstrates](#section-3-1)
- [4. Maintain the illustrations](#section-4)

---

<a name="section-1"></a>

## 1. Technology and asset design

| Format / tool | Purpose | Reason |
|---|---|---|
| Figma frames | Original interface designs | Explain intended screens and navigation |
| PNG exports | Local documentation images | Render in GitHub without temporary export URLs |
| Markdown relative links | Reference tracked image files | Work from different branches and fresh clones |
| Mermaid | Show screen progression | Explain workflow without another image dependency |

These files are documentation assets, not production frontend resources or actual run logs.

---

<a name="section-2"></a>

## 2. Image inventory

| File | Figma node |
|---|---|
| dashboard-projects.png | [28:51](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-51) |
| new-plan.png | [28:178](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-178) |
| execution-overview.png | [28:282](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-282) |
| execution-tools.png | [28:1059](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-1059) |
| roadmap.png | [28:1635](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-1635) |
| save-plan.png | [28:2460](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-2460) |
| revision-comparison.png | [28:2594](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-2594) |
| settings.png | [31:201](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=31-201) |

See the [main README](../../README.md) and [frontend guide](../../frontend/README.md) for how to use the application.

---

<a name="section-3"></a>
<a name="where-the-illustrations-fit"></a>

## 3. UI walkthrough and interpretation

~~~mermaid
flowchart LR
    D["Dashboard"] --> N["New plan"]
    N --> E["Execution overview"]
    E --> T["Tools"]
    T --> R["Roadmap"]
    R --> S["Save / export"]
    S --> C["Compare revisions"]
    D --> X["Settings"]
~~~

<a name="section-3-1"></a>

### 3.1. What each image demonstrates

| Illustration purpose | What to explain | What not to infer |
|---|---|---|
| Dashboard/new plan | Project selection and request/capacity entry | Actual saved project count or live provider success |
| Execution/tools | Observable agent activity and source inspection | Measured latency, tokens or actual tool results in the design |
| Roadmap/save | Review structure and explicit persistence action | Automatic successful save or semantic quality |
| Comparison/settings | Exact history and configuration inspection | That all design labels exactly match current runtime |

These are original design exports, not generated substitutes or captured application runs. The actual implementation and typed API are authoritative for behavior. Keep the source Figma node links and images together; use relative PNG paths so GitHub renders them without temporary export URLs. Before public distribution confirm rights to the design and embedded assets and inspect visible content. See [public release](../PUBLIC_RELEASE.md).

---

<a name="section-4"></a>

## 4. Maintain the illustrations

Keep each PNG and its original Figma node link together. Inspect design labels and sensitive data before publishing. Label design examples as synthetic; only actual recorded execution evidence belongs in measured evaluation. If the implementation changes, update the relevant [user guide](../../frontend/README.md) and image description. Do not claim a new runtime screenshot unless one was actually captured.
