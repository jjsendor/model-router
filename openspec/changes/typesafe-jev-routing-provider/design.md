# Design

## Context

See `proposal.md` for motivation and `specs/routing-provider-selection/spec.md` for behavior. The current Python CLI always selects through OpenAI Decisions, then generates through OpenAI Responses. TypeSafe documents a synchronous Python SDK (`typesafe-sdk`) with `TypeSafeClient`, `Choice`, and `system_one`; it reads `TYPESAFE_API_KEY` from the environment.

## Goals / Non-Goals

**Goals:**
- Keep the decision-provider choice separate from the OpenAI response-generation client.
- Reuse one OpenAI model candidate set for both selection providers.
- Make provider selection injectable so routing and error paths can be tested without network calls.

**Non-Goals:**
- Using Jev to generate responses, adding non-OpenAI response models, or automatically falling back between decision providers.
- Persisting provider settings or adding configuration files; the provider is selected per CLI invocation.

## Decisions

- **Add `--decision-provider` with `openai` and `typesafe` values, defaulting to `openai`.** This preserves existing invocations while making the alternative explicit. A separate setting for response generation is unnecessary because the response provider and candidate models remain OpenAI.
- **Implement Jev selection with the TypeSafe Python SDK.** Create a `TypeSafeClient` using `jev-latest`, pass the original prompt as `state`, and ask a `Choice` question whose criteria are the existing OpenAI model IDs and descriptions. Read the selected ID from the named choice answer. This uses the documented typed API instead of parsing generated text or adding direct HTTP handling.
- **Keep OpenAI Responses generation as a shared second step.** Whichever selector is chosen, validate its result against the existing candidate set, then pass that model ID and the original prompt to the existing Responses API client. This avoids provider-specific generation behavior.
- **Use provider-specific credentials and explicit errors.** OpenAI Decisions requires `OPENAI_API_KEY`; TypeSafe selection requires `TYPESAFE_API_KEY`; either selection path still requires `OPENAI_API_KEY` for response generation. Missing credentials, SDK errors, missing answers, and invalid choices stop the request without trying another selector.
- **Test the provider adapters with mocked clients.** Assert the TypeSafe state, Jev model, named Choice criteria, selected model propagation, and no response call after selection errors. No live API credentials are required for tests.

## Risks / Trade-offs

- [The TypeSafe SDK or Jev response contract can evolve] → Pin a supported lower bound in project dependencies and test against the documented SDK types; keep provider-specific parsing isolated.
- [Using Jev adds a second provider call and credential to that CLI path] → Document that TypeSafe mode requires both API keys and report missing credentials before generation.
- [A provider can return an absent, refused, or unsupported choice] → Validate the named answer and candidate membership; fail rather than route to an unintended model.

## Migration Plan

No persisted data or configuration needs migration. Existing CLI calls continue to use OpenAI Decisions by default. Users opting into TypeSafe set `TYPESAFE_API_KEY` in addition to the existing `OPENAI_API_KEY` used for response generation.
