from contextlib import nullcontext
import json
import os
import urllib.error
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
    select_model_for_prompt,
    select_model_with_clef,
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

    def test_select_model_for_prompt_returns_model_without_generating_response(self):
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

        model = select_model_for_prompt("Explain a database index", client)

        self.assertEqual(model, "gpt-6.2-sol")
        client.decisions.create.assert_called_once()
        client.responses.create.assert_not_called()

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


class ClefSelectionTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(
            os.environ,
            {
                "CLOUDFLARE_ACCOUNT_ID": "account-id",
                "CLOUDFLARE_AUTH_TOKEN": "cloudflare-token",
            },
            clear=True,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_select_model_submits_prompt_and_choices_to_cloudflare(self):
        http_request = Mock(
            return_value=json.dumps(
                {
                    "success": True,
                    "result": {
                        "model": "clef",
                        "answers": {
                            "response_model": {
                                "type": "choice",
                                "choice": "gpt-6.2-astra",
                                "probabilities": {"gpt-6.2-astra": 1.0},
                                "confidence": 1.0,
                            }
                        },
                        "usage": {"input_tokens": 10, "output_tokens": 0},
                    },
                }
            ).encode("utf-8")
        )

        model = select_model_with_clef(
            "Explain a database index",
            http_request=http_request,
        )

        self.assertEqual(model, "gpt-6.2-astra")
        http_request.assert_called_once()
        request, timeout = http_request.call_args.args
        self.assertEqual(
            request.full_url,
            "https://api.cloudflare.com/client/v4/accounts/account-id/ai/run/"
            "@cf/cloudflare/clef",
        )
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.headers["Authorization"], "Bearer cloudflare-token")
        self.assertEqual(request.headers["Content-type"], "application/json")
        self.assertEqual(timeout, 30)

        payload = json.loads(request.data)
        self.assertEqual(payload["model"], "clef")
        self.assertEqual(payload["state"], "Explain a database index")
        question = payload["questions"]["response_model"]
        self.assertEqual(question["type"], "choice")
        self.assertEqual(
            question["criteria"],
            {choice["value"]: choice["description"] for choice in MODEL_CHOICES},
        )

    def test_absent_or_unsupported_clef_choice_is_rejected(self):
        responses = (
            {"answers": {}},
            {
                "answers": {
                    "response_model": {
                        "type": "choice",
                        "choice": "another-model",
                    }
                }
            },
            {
                "answers": {
                    "response_model": {
                        "type": "score",
                        "choice": "gpt-6.2-sol",
                    }
                }
            },
        )
        for result in responses:
            with self.subTest(result=result):
                http_request = Mock(
                    return_value=json.dumps({"success": True, "result": result}).encode()
                )
                with self.assertRaises(ModelSelectionError):
                    select_model_with_clef("Choose a model", http_request)

    def test_invalid_provider_response_and_transport_errors_are_reported(self):
        for response, error in (
            (b"not-json", "invalid JSON"),
            (json.dumps({"success": False, "errors": [{"message": "unauthorized"}]}).encode(),
             "unauthorized"),
        ):
            with self.subTest(response=response):
                with self.assertRaisesRegex(ModelSelectionError, error):
                    select_model_with_clef("Choose a model", Mock(return_value=response))

        with self.assertRaisesRegex(ModelSelectionError, "request failed"):
            select_model_with_clef(
                "Choose a model",
                Mock(side_effect=urllib.error.URLError("service unavailable")),
            )

    def test_missing_cloudflare_credentials_stop_before_request(self):
        for environment in (
            {"CLOUDFLARE_ACCOUNT_ID": "account-id"},
            {"CLOUDFLARE_AUTH_TOKEN": "cloudflare-token"},
            {},
        ):
            with self.subTest(environment=environment):
                http_request = Mock()
                with patch.dict(os.environ, environment, clear=True):
                    with self.assertRaisesRegex(
                        ModelSelectionError,
                        "Cloudflare Clef requires",
                    ):
                        select_model_with_clef("Choose a model", http_request)
                http_request.assert_not_called()

    def test_route_generates_response_with_clef_selected_model(self):
        openai_client = Mock()
        openai_client.responses.create.return_value = SimpleNamespace(
            output_text="An index speeds up lookups.",
        )
        http_request = Mock(
            return_value=json.dumps(
                {
                    "success": True,
                    "result": {
                        "answers": {
                            "response_model": {
                                "type": "choice",
                                "choice": "gpt-6.2-sol",
                            }
                        }
                    },
                }
            ).encode()
        )

        result = route_prompt(
            "Explain a database index",
            openai_client,
            decision_provider="clef",
            clef_http_request=http_request,
        )

        self.assertEqual(
            result,
            RouteResult(
                model="gpt-6.2-sol",
                response="An index speeds up lookups.",
            ),
        )
        openai_client.decisions.create.assert_not_called()
        openai_client.responses.create.assert_called_once_with(
            model="gpt-6.2-sol",
            input="Explain a database index",
        )

    def test_route_does_not_generate_or_fall_back_after_clef_failure(self):
        for response, side_effect in (
            (
                json.dumps(
                    {
                        "success": True,
                        "result": {
                            "answers": {
                                "response_model": {
                                    "type": "choice",
                                    "choice": "unsupported-model",
                                }
                            }
                        },
                    }
                ).encode(),
                None,
            ),
            (None, urllib.error.URLError("service unavailable")),
        ):
            with self.subTest(side_effect=side_effect):
                openai_client = Mock()
                http_request = Mock(return_value=response, side_effect=side_effect)
                with self.assertRaises(ModelSelectionError):
                    route_prompt(
                        "Explain a database index",
                        openai_client,
                        decision_provider="clef",
                        clef_http_request=http_request,
                    )

                openai_client.decisions.create.assert_not_called()
                openai_client.responses.create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
