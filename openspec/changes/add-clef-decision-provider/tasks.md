# Tasks

## 1. Cloudflare Clef adapter

- [x] 1.1 Implement Clef selection through the Workers AI account endpoint using the shared model choices and required Cloudflare credentials; verify adapter behavior with mocked HTTP responses.
- [x] 1.2 Test the request URL, authorization, payload, valid choice parsing, missing or unsupported choices, malformed responses, missing credentials, and provider/network failures; verify failures do not trigger response generation.

## 2. Router and CLI integration

- [x] 2.1 Add `clef` to the decision-provider routing and CLI choices while preserving the OpenAI default and shared OpenAI response step; verify success, invalid choice, and no-fallback cases with unit tests.
- [x] 2.2 Document `--decision-provider clef`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_AUTH_TOKEN`, and the continued need for `OPENAI_API_KEY`; verify the README example matches the CLI.

## 3. Integration verification

- [x] 3.1 Run the full test suite and validate the OpenSpec change; verify both complete successfully.
