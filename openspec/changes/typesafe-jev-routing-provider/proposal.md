# Proposal

## Why

The router currently uses OpenAI Decisions as its only model-selection engine. Supporting TypeSafe Jev as an alternative gives callers a choice of decision provider while retaining OpenAI models for answer generation.

## What Changes

- Add `--decision-provider {openai,typesafe}` to select OpenAI Decisions or TypeSafe Jev for choosing a response model; default to OpenAI Decisions to preserve current behavior.
- Add TypeSafe Jev integration using its typed Choice API and `TYPESAFE_API_KEY`.
- Keep the candidate response models and answer generation on OpenAI unchanged regardless of the selected decision provider.
- Surface provider errors without silently switching providers or choosing a fallback response model.

## Capabilities

### New Capabilities
- `routing-provider-selection`: Choose the decision provider through the CLI while routing only to the configured OpenAI response models.

### Modified Capabilities

## Impact

- Affects the Python CLI, routing provider integration, dependencies, tests, and README usage.
- TypeSafe Jev requires its SDK and `TYPESAFE_API_KEY`; OpenAI response generation continues to require `OPENAI_API_KEY`.
- Existing invocations remain compatible by defaulting the provider option to OpenAI Decisions.
