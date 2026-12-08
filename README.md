# model-router
A simple model router using OpenAI’s Decisions API.

## Routing flow

The router sends each prompt to `POST /v1/decisions` using `gpt-6-luna`
and a named `choice` question. The choices are `gpt-6.2-astra` for complex
reasoning, `gpt-6.2-sol` for general use, and `gpt-6-luna` for cost-sensitive
workloads. The decision response's `answers` entry named `response_model`
contains the selected model ID in its `choice` field.

The same prompt is then sent to `POST /v1/responses` with that model ID. Both
requests use bearer authentication from `OPENAI_API_KEY`. The CLI returns the
selected model ID and generated response together.

## Install and run

Create a virtual environment and install the project:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

Set your OpenAI API key and pass a prompt to the CLI:

```sh
export OPENAI_API_KEY="your-api-key"
.venv/bin/model-router "Explain a database index in one sentence."
```

The CLI writes one JSON object to stdout:

```json
{"model":"gpt-6.2-sol","response":"A database index helps the database find rows without scanning the entire table."}
```

The `model` field is the response model selected for that prompt. Decision or
generation failures are written to stderr and return a non-zero exit status.
