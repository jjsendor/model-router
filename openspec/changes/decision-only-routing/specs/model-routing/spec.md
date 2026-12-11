# Spec Delta

## Purpose

Routes prompts to an appropriate response model and lets callers inspect the selected model without generating a response.

## ADDED Requirements

### Requirement: Return a model decision without generating a response
The CLI SHALL support a `--decision-only` option that returns the selected model without submitting the prompt for response generation.

#### Scenario: Decision-only selection succeeds
- **WHEN** a caller supplies a prompt with `--decision-only` and model selection succeeds
- **THEN** the CLI writes a JSON object containing only the selected model identifier and does not generate a response

#### Scenario: Decision-only uses the configured provider
- **WHEN** a caller supplies `--decision-only` with a supported `--decision-provider`
- **THEN** the CLI selects the model using that provider and returns its selection without generating a response

### Requirement: Preserve response generation by default
The CLI SHALL retain its current model-selection and response-generation behavior when `--decision-only` is not supplied.

#### Scenario: Caller omits decision-only option
- **WHEN** a caller submits a prompt without `--decision-only` and routing and generation succeed
- **THEN** the CLI writes a JSON object containing both the selected model identifier and generated response

### Requirement: Report decision-only selection failures
The CLI SHALL report model-selection failures in decision-only mode without returning a successful model result.

#### Scenario: Decision-only selection fails
- **WHEN** model selection fails while `--decision-only` is supplied
- **THEN** the CLI writes the error to stderr, returns a non-zero exit status, and writes no result to stdout
