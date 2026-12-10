from contextlib import nullcontext
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from typesafe_sdk import Choice, TypeSafeError

from model_router.router import (
    DECISION_MODEL,
    MODEL_CHOICES,
    ModelSelectionError,
    ResponseGenerationError,
    RouteResult,
    route_prompt,
    select_model,
    select_model_with_typesafe,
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

    def test_typesafe_jev_selects_model_used_by_openai_responses(self):
        openai_client = Mock()
        openai_client.responses.create.return_value = SimpleNamespace(
            output_text="An index speeds up lookups.",
        )
        typesafe_client = Mock()
        typesafe_client.system_one.return_value = SimpleNamespace(
            choices={
                "response_model": SimpleNamespace(choice="gpt-6.2-astra"),
            }
        )

        result = route_prompt(
            "Explain a database index",
            openai_client,
            decision_provider="typesafe",
            typesafe_client_factory=lambda: nullcontext(typesafe_client),
        )

        self.assertEqual(
            result,
            RouteResult(
                model="gpt-6.2-astra",
                response="An index speeds up lookups.",
            ),
        )
        typesafe_client.system_one.assert_called_once()
        request = typesafe_client.system_one.call_args.kwargs
        self.assertEqual(request["state"], "Explain a database index")
        self.assertEqual(set(request["questions"]), {"response_model"})
        question = request["questions"]["response_model"]
        self.assertIsInstance(question, Choice)
        self.assertEqual(
            question.criteria,
            {choice["value"]: choice["description"] for choice in MODEL_CHOICES},
        )
        openai_client.decisions.create.assert_not_called()
        openai_client.responses.create.assert_called_once_with(
            model="gpt-6.2-astra",
            input="Explain a database index",
        )

    def test_typesafe_selector_returns_named_model_choice(self):
        client = Mock()
        client.system_one.return_value = SimpleNamespace(
            choices={
                "response_model": SimpleNamespace(choice="gpt-6-luna"),
            }
        )

        self.assertEqual(
            select_model_with_typesafe("Summarize this briefly", client),
            "gpt-6-luna",
        )

    def test_typesafe_provider_failure_does_not_fall_back_or_generate(self):
        openai_client = Mock()
        typesafe_client = Mock()
        typesafe_client.system_one.side_effect = TypeSafeError("service unavailable")

        with self.assertRaisesRegex(ModelSelectionError, "TypeSafe Jev request failed"):
            route_prompt(
                "Explain a database index",
                openai_client,
                decision_provider="typesafe",
                typesafe_client_factory=lambda: nullcontext(typesafe_client),
            )

        openai_client.decisions.create.assert_not_called()
        openai_client.responses.create.assert_not_called()

    def test_typesafe_missing_api_key_does_not_call_openai(self):
        openai_client = Mock()

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True):
            with self.assertRaisesRegex(ModelSelectionError, "TypeSafe Jev request failed"):
                route_prompt(
                    "Explain a database index",
                    openai_client,
                    decision_provider="typesafe",
                )

        openai_client.decisions.create.assert_not_called()
        openai_client.responses.create.assert_not_called()

    def test_missing_openai_api_key_stops_before_typesafe_selection(self):
        typesafe_client_factory = Mock()

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ModelSelectionError, "OpenAI client setup failed"):
                route_prompt(
                    "Explain a database index",
                    decision_provider="typesafe",
                    typesafe_client_factory=typesafe_client_factory,
                )

        typesafe_client_factory.assert_not_called()

    def test_typesafe_absent_or_unsupported_choice_does_not_generate(self):
        for choices in ({}, {"response_model": SimpleNamespace(choice="other-model")}):
            with self.subTest(choices=choices):
                openai_client = Mock()
                typesafe_client = Mock()
                typesafe_client.system_one.return_value = SimpleNamespace(
                    choices=choices,
                )

                with self.assertRaises(ModelSelectionError):
                    route_prompt(
                        "Explain a database index",
                        openai_client,
                        decision_provider="typesafe",
                        typesafe_client_factory=lambda: nullcontext(typesafe_client),
                    )

                openai_client.responses.create.assert_not_called()
                openai_client.decisions.create.assert_not_called()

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
