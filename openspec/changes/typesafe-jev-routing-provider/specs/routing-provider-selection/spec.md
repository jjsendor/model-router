# Spec Delta

## Purpose

Lets callers choose which decision provider selects an OpenAI response model for each prompt, without changing the available response models or answer-generation provider.

## ADDED Requirements

### Requirement: Select the decision provider from the CLI
The CLI SHALL accept `--decision-provider openai` or `--decision-provider typesafe`, and SHALL default to `openai` when the option is omitted.

#### Scenario: Existing invocation omits the provider option
- **WHEN** a caller runs the CLI with a prompt and no provider option
- **THEN** the router selects the response model using OpenAI Decisions

#### Scenario: Caller selects TypeSafe Jev
- **WHEN** a caller runs the CLI with `--decision-provider typesafe`
- **THEN** the router selects the response model using TypeSafe Jev

#### Scenario: Caller supplies an unsupported provider
- **WHEN** a caller supplies a `--decision-provider` value other than `openai` or `typesafe`
- **THEN** the CLI reports an argument error and does not make a provider request

### Requirement: TypeSafe Jev selects only OpenAI response models
When TypeSafe Jev is selected, the router SHALL ask Jev to choose from the configured OpenAI response-model candidates and SHALL generate the response using the chosen model through OpenAI.

#### Scenario: Jev selects a configured OpenAI model
- **WHEN** Jev returns one of the configured OpenAI model identifiers
- **THEN** the router generates the response through OpenAI using that identifier and returns the selected identifier with the response

#### Scenario: Jev does not return a configured model
- **WHEN** Jev returns no valid choice or an identifier outside the configured OpenAI model candidates
- **THEN** the router reports a selection error and does not generate a response

### Requirement: Use credentials for the selected provider and response generation
The router SHALL use `TYPESAFE_API_KEY` for TypeSafe Jev selection and `OPENAI_API_KEY` for OpenAI operations, and SHALL report missing credentials or provider failures without switching providers.

#### Scenario: TypeSafe selection is chosen
- **WHEN** a caller selects TypeSafe Jev and either required provider credential is missing or either provider request fails
- **THEN** the CLI reports the failure and exits unsuccessfully without using OpenAI Decisions as a fallback
