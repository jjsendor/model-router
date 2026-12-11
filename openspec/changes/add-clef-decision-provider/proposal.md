# Proposal

## Why

The router currently offers OpenAI Decisions and TypeSafe Jev for choosing an OpenAI response model. Adding Cloudflare's Clef decision model gives callers a third selector while retaining the existing response models and generation path.

## What Changes

- Add `clef` as a `--decision-provider` option while preserving `openai` as the default.
- Use Cloudflare Workers AI's Clef model to select from the configured OpenAI response-model candidates.
- Require Cloudflare account credentials for Clef selection and keep OpenAI credentials for response generation.
- Report selection and provider failures without silently falling back to another decision provider or model.

## Capabilities

### New Capabilities
- `clef-decision-provider`: Use Cloudflare Clef as an explicit decision provider for selecting an OpenAI response model.

### Modified Capabilities

## Impact

- Affects the Python CLI, routing logic, tests, and README.
- Clef selection uses the Cloudflare Workers AI endpoint for `@cf/cloudflare/clef` and requires `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_AUTH_TOKEN`; response generation continues to require `OPENAI_API_KEY`.
- Existing invocations remain compatible because the default decision provider stays OpenAI.
