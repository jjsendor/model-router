# Spec Delta

## Purpose

Routes each caller prompt to an OpenAI model selected for that prompt by the OpenAI Decisions API, then returns the selected model's response.

## ADDED Requirements

### Requirement: Select a model for each prompt
The router SHALL submit each valid prompt to the OpenAI Decisions API and use its selected OpenAI model for response generation.

#### Scenario: Decision selects an available model
- **WHEN** a caller submits a valid prompt and the Decisions API selects an available OpenAI model
- **THEN** the router uses that model to generate a response to the same prompt

### Requirement: Return the selected model and response
The router SHALL return the generated response together with the model selected for the prompt.

#### Scenario: Prompt is answered
- **WHEN** response generation succeeds using the model selected by the Decisions API
- **THEN** the caller receives both the response and the selected model identifier

### Requirement: Report routing and generation failures
The router SHALL report decision or response-generation failures to the caller and SHALL NOT silently substitute a different model.

#### Scenario: Model selection fails
- **WHEN** the Decisions API fails or does not select an available OpenAI model
- **THEN** the router reports a routing error and does not generate a response using an unselected model

#### Scenario: Response generation fails
- **WHEN** response generation fails after a model has been selected
- **THEN** the router reports the generation error to the caller
