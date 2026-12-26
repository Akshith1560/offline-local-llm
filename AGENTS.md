# Offline Local LLM — Agent Guidelines

## Overview
Offline Local LLM System — a production-ready, completely offline AI assistant (Ollama/vLLM + ChromaDB) with a React + TailwindCSS frontend (`frontend/`).

## Repo conventions
- `DESIGN.md` (root): NVIDIA design-system token reference (colors, typography, spacing, radii, elevation). Applied to `frontend/src/index.css` CSS variables (`--nz-*`) and `frontend/tailwind.config.js` theme extensions (`nvidia.*`).
- `frontend/`: React (CRA 5) + Tailwind v3. Commands run inside `frontend/`:
  - `npm install` | `npm start` | `npm run build` | `npm test` | `npx eslint src`
- Brand: preserve offline-local-llm identity ("Offline Local LLM", secure/private AI assistance, offline-first). Do NOT add NVIDIA logos/wordmarks/trademarks.
- Cost: strictly $0 / ₹0 additional. No paid services, no external fonts, no telemetry.

## Git workflow
- Design work happens on isolated branch `design/nvidia-design-system` (created from clean `main`).
- Never merge to `main`; never force-push; never copy NVIDIA logos/trademarks.
- Preserve the original offline edition, branding, and all existing tests/builds.

## Verification
- Stage 4: lint, unit/integration tests, and production build must pass without weakening assertions.
