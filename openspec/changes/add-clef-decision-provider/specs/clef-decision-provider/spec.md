# Spec Delta

## Purpose

Enables the router to offer Cloudflare Clef as a decision model, selecting from existing OpenAI response candidates while keeping response generation on OpenAI.

## ADDED Requirements

### Requirement: Expose Clef as a decision provider
The CLI SHALL accept `--decision-provider clef` while preserving `openai` as the default decision provider and retaining the existing provider choices.

#### Scenario: Caller selects Clef
- **WHEN** a caller runs the CLI with `--decision-provider clef`
- **THEN** the router selects the response model using Cloudflare Clef

#### Scenario: Existing invocation omits the provider option
- **WHEN** a caller runs the CLI with a prompt and no provider option
- **THEN** the router continues to select the response model using OpenAI Decisions

### Requirement: Select an OpenAI response model using Clef
When Clef is selected, the router SHALL submit the prompt and a choice question containing the configured OpenAI response-model candidates to Cloudflare's Clef model, validate the returned choice, and generate the response through OpenAI using that choice.

#### Scenario: Clef selects a configured model
- **WHEN** Cloudflare Clef returns a choice matching one of the configured OpenAI response-model identifiers
- **THEN** the router generates the response through OpenAI using that identifier and returns the selected identifier with the response

#### Scenario: Clef returns no configured model
- **WHEN** Cloudflare Clef returns no valid choice or an identifier outside the configured OpenAI response-model candidates
- **THEN** the router reports a selection error and does not generate a response

### Requirement: Use credentials for Clef selection and response generation
The router SHALL use `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_AUTH_TOKEN` for Clef selection and `OPENAI_API_KEY` for OpenAI operations, and SHALL report missing credentials or provider failures without switching providers.

#### Scenario: Clef selection is chosen without required credentials
- **WHEN** a caller selects Clef and a required Cloudflare or OpenAI credential is missing
- **THEN** the CLI reports the failure and exits unsuccessfully without making an unauthorized request or selecting another provider

#### Scenario: Clef or response generation fails
- **WHEN** a Cloudflare request fails or OpenAI response generation fails after Clef selection
- **THEN** the CLI reports the failure and exits unsuccessfully without using another decision provider or an unselected response model
