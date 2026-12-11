# model-router
A simple model router that selects an OpenAI response model for each prompt.

## Routing flow

By default, the router sends each prompt to OpenAI Decisions at
`POST /v1/decisions`, using `gpt-6-luna` and a named `choice` question. You can
instead select a model with TypeSafe Jev using `--decision-provider typesafe`,
or Cloudflare Workers AI Clef using `--decision-provider clef`. All decision
providers choose from the same OpenAI response models: `gpt-6.2-astra` for
complex reasoning, `gpt-6.2-sol` for general use, and `gpt-6-luna` for
cost-sensitive workloads.

The same prompt is then sent to OpenAI Responses at `POST /v1/responses` with
the selected model ID. OpenAI response generation always requires
`OPENAI_API_KEY`. OpenAI Decisions also uses that key; TypeSafe Jev selection
requires `TYPESAFE_API_KEY`; Clef selection requires
`CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_AUTH_TOKEN`. No automatic provider
fallback is performed. The CLI returns the selected model ID and generated
response together.

## Install and run

Create a virtual environment and install the project:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

Set your OpenAI API key and pass a prompt to use the default OpenAI Decisions
provider:

```sh
export OPENAI_API_KEY="your-api-key"
.venv/bin/model-router "Explain a database index in one sentence."
```

To select the model with TypeSafe Jev, set its API key as well and choose the
provider explicitly:

```sh
export TYPESAFE_API_KEY="your-typesafe-api-key"
.venv/bin/model-router --decision-provider typesafe \
  "Explain a database index in one sentence."
```

To select the model with Cloudflare Clef, set its account credentials and
choose the provider explicitly:

```sh
export CLOUDFLARE_ACCOUNT_ID="your-cloudflare-account-id"
export CLOUDFLARE_AUTH_TOKEN="your-cloudflare-api-token"
.venv/bin/model-router --decision-provider clef \
  "Explain a database index in one sentence."
```

The `--decision-provider` option accepts `openai`, `typesafe`, or `clef` and
defaults to `openai`.

Add `--decision-only` to run model selection without generating a response.
It can be combined with any `--decision-provider` value:

```sh
.venv/bin/model-router --decision-only \
  "Explain a database index in one sentence."
```

By default, the CLI writes the selected model and generated response as one JSON
object:

```json
{"model":"gpt-6.2-sol","response":"A database index helps the database find rows without scanning the entire table."}
```

With `--decision-only`, it writes only the selected model:

```json
{"model":"gpt-6.2-sol"}
```

The `model` field is the response model selected for that prompt. Decision or
generation failures are written to stderr and return a non-zero exit status.
