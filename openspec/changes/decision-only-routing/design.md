# Design

## Context

See `proposal.md` for the motivation and `specs/model-routing/spec.md` for the observable behavior. The CLI currently delegates selection and response generation to `route_prompt`; selection is already implemented separately for each supported provider.

## Goals / Non-Goals

**Goals:**
- Reuse the same provider selection and validation path for both CLI modes.
- Keep response generation and its result contract unchanged in the default mode.
- Make the decision-only output unambiguously model-only JSON.

**Non-Goals:**
- Add decision-only behavior to a new public service or API.
- Change provider selection prompts, available models, credentials, or fallback behavior.

## Decisions

- Extract or expose a shared routing-selection entry point in the router. `route_prompt` will use it before generating a response, while decision-only CLI calls use it directly. This avoids duplicating provider dispatch and validation, and avoids making `RouteResult.response` optional.
- Add `--decision-only` as a boolean CLI option. When set, serialize the selected model as a JSON object with a `model` field and do not call the response-generation API. When absent, preserve the current `route_prompt` call and JSON shape.
- Pass the existing `--decision-provider` value through the same shared selection path, so decision-only behavior works with OpenAI Decisions, TypeSafe Jev, and Cloudflare Clef.

## Risks / Trade-offs

- [Selection logic could diverge between modes] → Keep provider dispatch and model validation in one shared router entry point, and test that each provider works in decision-only mode.
- [A future CLI change could accidentally generate a response in decision-only mode] → Test that the response-generation path is not invoked when the option is set.

## Migration Plan

No migration is required. Existing invocations retain their current behavior; callers can opt into decision-only mode with `--decision-only`.
