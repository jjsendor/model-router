# Tasks

## 1. Share model selection between routing modes

- [x] 1.1 Extract the provider dispatch and model validation into a reusable router selection entry point; verify router tests cover successful selection and the existing response-generation flow.

## 2. Add the decision-only CLI mode

- [x] 2.1 Add `--decision-only` and return model-only JSON without invoking response generation; verify CLI tests cover all decision providers, selection errors, and the unchanged default output.
- [x] 2.2 Document the option and its model-only JSON output in the README; verify the documented invocation and output match the CLI behavior.

## 3. Integration verification

- [x] 3.1 Run the complete test suite and OpenSpec validation; verify both commands pass.
