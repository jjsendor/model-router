# Design

## Context

See `proposal.md` for motivation. The repository currently has no runtime code, tests, or dependency setup, so this design defines a small provider-backed flow without assuming an existing application framework.

## Goals / Non-Goals

**Goals:**
- Keep model selection separate from response generation so the selected model is explicit and can be returned with the answer.
- Validate the selected model before using it, and surface provider errors without silently routing elsewhere.
- Keep provider credentials outside source control.

**Non-Goals:**
- Supporting providers other than OpenAI, user-defined routing rules, or automatic fallback/retry to a different model.
- Building a multi-turn conversation store or a model benchmarking system.

## Decisions

- **Use a sequential two-call flow.** Submit the input prompt to the OpenAI Decisions API, then use its selected model identifier to generate the response. This keeps the selection decision authoritative; choosing a model locally or calling generation before selection would bypass the requested routing behavior.
- **Return the model identifier with the generated response.** Callers can see which model handled each prompt without needing a separate lookup. Keep the external response shape minimal and document it alongside the entry point.
- **Fail explicitly when selection or generation fails.** Do not substitute a default model because that would conceal a failed decision and produce behavior different from the selected route.
- **Use environment-based credentials and the official OpenAI integration available for the chosen runtime.** The repository has no established language or framework, so select the simplest supported runtime and dependency during implementation rather than introducing a larger service architecture.
- **Start with a command-line interface.** No caller or application exists yet, and a CLI accepts a prompt and prints the result without requiring a server or client SDK. A library or HTTP API can be added later if a concrete consumer needs it.
- **Confirm endpoint and response details against the current OpenAI Decisions API contract before implementation.** The repository names the API but contains no contract or code; use the documented decision result to validate the selected model and invoke generation.

## Risks / Trade-offs

- [The Decisions API contract, supported model identifiers, or runtime support may differ from assumptions] → Verify the current official API contract and supported models before choosing the dependency and finalizing the integration.
- [Prompts are transmitted to OpenAI for both selection and generation] → Make the provider boundary explicit in documentation and avoid logging prompt contents or credentials.
- [A provider outage prevents both selection and response generation] → Return a clear error to the caller; fallback routing is intentionally out of scope.

## Migration Plan

No migration is required because the repository has no existing runtime or callers. Document the required credential and how to invoke the router when implementation is added.
