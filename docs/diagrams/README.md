# Diagrams

The architecture diagrams used by the [project README](../../README.md) and [docs/ARCHITECTURE.md](../ARCHITECTURE.md). They are kept as code and rendered to images with one fixed style, so they look the same on every device and in GitHub's light and dark themes.

| Diagram | Image | Source |
| :--- | :--- | :--- |
| System context | [`01-system-context.png`](01-system-context.png) | [`src/01-system-context.mmd`](src/01-system-context.mmd) |
| System architecture (containers) | [`system-architecture.svg`](system-architecture.svg) | [`tools/draw_key_diagrams.py`](tools/draw_key_diagrams.py) |
| Deployment | [`deployment.svg`](deployment.svg) | [`tools/draw_key_diagrams.py`](tools/draw_key_diagrams.py) |
| AI service components | [`ai-service-architecture.svg`](ai-service-architecture.svg) | [`tools/draw_key_diagrams.py`](tools/draw_key_diagrams.py) |
| Data flow, level 0 | [`dfd-level-0.svg`](dfd-level-0.svg) | [`tools/draw_key_diagrams.py`](tools/draw_key_diagrams.py) |
| Data flow, level 1 | [`dfd-level-1.svg`](dfd-level-1.svg) | [`tools/draw_key_diagrams.py`](tools/draw_key_diagrams.py) |
| Checkout sequence | [`07-sequence-checkout.png`](07-sequence-checkout.png) | [`src/07-sequence-checkout.mmd`](src/07-sequence-checkout.mmd) |
| Assistant request sequence | [`08-sequence-assistant.png`](08-sequence-assistant.png) | [`src/08-sequence-assistant.mmd`](src/08-sequence-assistant.mmd) |
| Order state machine | [`09-state-order.png`](09-state-order.png) | [`src/09-state-order.mmd`](src/09-state-order.mmd) |
| Production stages | [`10-state-production.png`](10-state-production.png) | [`src/10-state-production.mmd`](src/10-state-production.mmd) |
| Data model | [`11-data-model.png`](11-data-model.png) | [`src/11-data-model.mmd`](src/11-data-model.mmd) |
| Delivery pipeline | [`delivery-pipeline.svg`](delivery-pipeline.svg) | [`tools/draw_key_diagrams.py`](tools/draw_key_diagrams.py) |

## Updating a diagram

**Hand-laid-out diagrams** (the SVG files) are drawn on a fixed grid by a Python script with no dependencies. Edit the matching function in `tools/draw_key_diagrams.py`, then run:

```bash
python docs/diagrams/tools/draw_key_diagrams.py
```

**Mermaid diagrams** (the PNG files) are rendered from `src/*.mmd` with Playwright and sharp from `frontend/node_modules`. Run `npm ci` in `frontend/` once, then:

```bash
node docs/diagrams/tools/render-mermaid.cjs        # all diagrams
node docs/diagrams/tools/render-mermaid.cjs 09     # only files starting with 09
```

Open the result before committing, and update the diagram in the same pull request as the code change it describes.

## Style

| Element | Colour |
| :--- | :--- |
| People | light blue `#dbeafe` |
| Parts of this system (containers, processes) | dark blue `#1e3a8a` |
| Data stores | teal `#0f766e` / `#ccfbf1` |
| External systems | light grey `#f1f5f9` |
| Connectors and labels | slate `#64748b` |

Text is Arial throughout, so labels fit their boxes on Windows, macOS and Linux.
