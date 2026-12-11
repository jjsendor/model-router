# Design

## Context

See `proposal.md` for motivation and `specs/clef-decision-provider/spec.md` for the behavior contract. The router already separates decision-provider selection from OpenAI response generation, and shares one configured set of OpenAI model choices. The project currently has no Cloudflare SDK or general HTTP dependency.

Cloudflare documents Clef at `@cf/cloudflare/clef` through the Workers AI account REST endpoint. The request supplies a `state` and typed `questions`; a choice answer includes its selected `choice` and probability data.

## Goals / Non-Goals

**Goals:**
- Keep Clef as a selector of the existing OpenAI response models.
- Keep provider selection explicit, with no silent fallback.
- Exercise the adapter and failure paths without live credentials or network calls.

**Non-Goals:**
- Use Clef to generate the final response or add non-OpenAI response models.
- Add media input support, alternate Cloudflare models, or persistent provider configuration.

## Decisions

- **Call Workers AI directly with the Python standard library.** Build the account endpoint using `CLOUDFLARE_ACCOUNT_ID`, authenticate with `CLOUDFLARE_AUTH_TOKEN`, and submit a JSON request for `@cf/cloudflare/clef`. The documented REST interface avoids introducing a Cloudflare SDK or HTTP package solely for this provider. Keep the HTTP boundary injectable for tests.
- **Reuse the existing model-choice definitions.** Send the original prompt as `state` and a named `response_model` choice question whose criteria are the current OpenAI model IDs and descriptions. This keeps Clef's candidate set aligned with OpenAI Decisions and TypeSafe Jev without duplicating model configuration.
- **Validate the named Clef answer before generation.** Require a choice answer for `response_model` and check its ID against the configured candidate set. Missing or unsupported choices and HTTP, JSON, or provider errors become selection failures; they stop routing without trying another selector. After validation, use the existing OpenAI Responses step unchanged.
- **Preserve current credentials and defaults.** The CLI defaults to OpenAI Decisions. Clef selection requires Cloudflare account credentials, and every response still requires `OPENAI_API_KEY`; TypeSafe Jev continues to use `TYPESAFE_API_KEY`.
- **Test the request contract and response handling offline.** Mock the HTTP boundary to verify the URL, authorization, payload, answer parsing, and error behavior, then verify the selected model reaches OpenAI response generation.

## Risks / Trade-offs

- [Cloudflare's REST response envelope or error shape may evolve] → Keep response decoding isolated, validate required fields explicitly, and test malformed and unsuccessful responses.
- [A direct REST integration requires maintaining HTTP and JSON error handling] → Use standard-library transport, translate network/provider failures into the router's existing selection error, and avoid success-shaped fallbacks.
- [Clef can return a candidate different from the other selectors] → Validate against the shared candidate set and use only the returned valid choice.

## Migration Plan

No persisted data or configuration needs migration. Existing invocations continue to use OpenAI Decisions. Callers opting into Clef set `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_AUTH_TOKEN`, retain `OPENAI_API_KEY`, and pass `--decision-provider clef`. Rollback is to remove the option and provider adapter while retaining the existing selectors.
