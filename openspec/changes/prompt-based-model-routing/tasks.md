# Tasks

## 1. Runtime and API Setup

- [x] 1.1 Confirm the current OpenAI Decisions API and response-generation contracts, including authentication and selected-model identifiers; record the request/response shapes in implementation documentation or tests.
- [x] 1.2 Establish the smallest supported runtime and a CLI that accepts a prompt and reads credentials from the environment; verify the CLI entry point with a focused test.

## 2. Prompt Routing

- [x] 2.1 Implement model selection for each prompt using the Decisions API; verify a focused test confirms the submitted prompt and selected model are handled correctly.
- [x] 2.2 Generate the response with the selected model and return both model identifier and response; verify a focused test asserts both output values.
- [x] 2.3 Surface decision and generation failures without selecting a fallback model; verify focused tests cover each failure path.

## 3. Usage Documentation

- [x] 3.1 Document installation, environment-based credentials, and CLI usage in the README; verify the documented invocation matches the implemented interface.
