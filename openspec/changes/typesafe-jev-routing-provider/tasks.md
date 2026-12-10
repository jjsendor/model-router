# Tasks

## 1. TypeSafe SDK Setup

- [x] 1.1 Add the TypeSafe Python SDK dependency and verify it installs alongside the OpenAI SDK in a clean virtual environment.

## 2. Provider Selection and Routing

- [x] 2.1 Add `--decision-provider {openai,typesafe}` with OpenAI as the default; verify CLI tests cover default selection, both explicit choices, and rejection of unsupported values.
- [x] 2.2 Implement TypeSafe Jev model selection using the existing OpenAI model candidates and pass the result to OpenAI response generation; verify mocked-client tests assert the Jev Choice request and selected model propagation.
- [x] 2.3 Surface missing credentials, provider failures, and absent or unsupported choices without provider fallback or response generation; verify focused tests cover each failure path.

## 3. Usage Documentation

- [x] 3.1 Document both provider choices, their required environment variables, and CLI examples in the README; verify the documented options match CLI help and the implemented argument parser.
