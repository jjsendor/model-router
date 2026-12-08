import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from model_router.router import (
    DECISION_MODEL,
    MODEL_CHOICES,
    ModelSelectionError,
    ResponseGenerationError,
    RouteResult,
    route_prompt,
    select_model,
)
from openai import OpenAIError


class ModelSelectionTests(unittest.TestCase):
    def test_select_model_submits_prompt_and_returns_decision_choice(self):
        client = Mock()
        client.decisions.create.return_value = SimpleNamespace(
            answers=[
                SimpleNamespace(
                    name="response_model",
                    type="choice",
                    choice="gpt-6.2-sol",
                )
            ]
        )

        model = select_model("Explain a database index", client)

        self.assertEqual(model, "gpt-6.2-sol")
        client.decisions.create.assert_called_once_with(
            model=DECISION_MODEL,
            input="Explain a database index",
            questions=[
                {
                    "type": "choice",
                    "name": "response_model",
                    "instructions": (
                        "Choose the best response model for this prompt. Use Astra "
                        "for complex reasoning or coding, Sol for general-purpose "
                        "work, and Luna for cost-sensitive or high-volume work."
                    ),
                    "choices": list(MODEL_CHOICES),
                }
            ],
        )

    def test_route_generates_with_selected_model_and_returns_both_values(self):
        client = Mock()
        client.decisions.create.return_value = SimpleNamespace(
            answers=[
                SimpleNamespace(
                    name="response_model",
                    type="choice",
                    choice="gpt-6.2-sol",
                )
            ]
        )
        client.responses.create.return_value = SimpleNamespace(
            output_text="An index speeds up lookups.",
        )

        result = route_prompt("Explain a database index", client)

        self.assertEqual(
            result,
            RouteResult(
                model="gpt-6.2-sol",
                response="An index speeds up lookups.",
            ),
        )
        client.responses.create.assert_called_once_with(
            model="gpt-6.2-sol",
            input="Explain a database index",
        )

    def test_decision_failure_does_not_call_response_generation(self):
        client = Mock()
        client.decisions.create.side_effect = OpenAIError("service unavailable")

        with self.assertRaisesRegex(ModelSelectionError, "Decisions API request failed"):
            route_prompt("Explain a database index", client)

        client.responses.create.assert_not_called()

    def test_invalid_decision_choice_does_not_call_response_generation(self):
        client = Mock()
        client.decisions.create.return_value = SimpleNamespace(
            answers=[
                SimpleNamespace(
                    name="response_model",
                    type="choice",
                    choice="unsupported-model",
                )
            ]
        )

        with self.assertRaisesRegex(ModelSelectionError, "unavailable model"):
            route_prompt("Explain a database index", client)

        client.responses.create.assert_not_called()

    def test_response_generation_failure_is_reported(self):
        client = Mock()
        client.decisions.create.return_value = SimpleNamespace(
            answers=[
                SimpleNamespace(
                    name="response_model",
                    type="choice",
                    choice="gpt-6.2-sol",
                )
            ]
        )
        client.responses.create.side_effect = OpenAIError("service unavailable")

        with self.assertRaisesRegex(
            ResponseGenerationError,
            "Responses API request failed",
        ):
            route_prompt("Explain a database index", client)

        client.responses.create.assert_called_once_with(
            model="gpt-6.2-sol",
            input="Explain a database index",
        )


if __name__ == "__main__":
    unittest.main()
