# Proposal

## Why

The repository describes a model router but currently has no implementation. A prompt-based routing flow will let callers use one entry point while an OpenAI decision service selects the model best suited to each prompt.

## What Changes

- Add a minimal routing capability that accepts a prompt, asks the OpenAI Decisions API to choose an OpenAI model, and sends the prompt to that model for a response.
- Return the selected model and generated response to the caller, and surface decision or generation failures rather than silently choosing a different model.

## Capabilities

### New Capabilities
- `model-routing`: Select an OpenAI model for each input prompt and return the generated response.

### Modified Capabilities

## Impact

- This is a greenfield implementation: the repository currently contains only a README and no application code, tests, or dependency configuration.
- Implementation will add the router and its API integration; credentials and exact request/response details must follow the OpenAI Decisions API contract.
