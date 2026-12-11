# Proposal

## Why

Callers currently have to pay for and wait on response generation even when they only need to know which model the router would choose. A decision-only mode makes model selection independently useful for inspection, orchestration, and cost-aware workflows.

## What Changes

- Add a `--decision-only` CLI option that runs the configured decision provider and returns the selected model without sending the prompt to the selected response model.
- Preserve the current default behavior when the option is not supplied.
- Keep the CLI's JSON output, returning only the selected model in decision-only mode.

## Capabilities

### New Capabilities
- `model-routing`: Select a response model and optionally return the decision without generating a response.

### Modified Capabilities

## Impact

- CLI argument parsing and JSON output in `src/model_router/cli.py`.
- Routing flow and result handling in `src/model_router/router.py`.
- CLI and router tests, plus README usage and output documentation.
- Decision-only mode applies to each supported decision provider: OpenAI Decisions, TypeSafe Jev, and Cloudflare Clef.
