import contextlib
import io
import json
import os
import unittest
from unittest.mock import patch

from model_router.cli import main
from model_router.router import (
    ModelSelectionError,
    ResponseGenerationError,
    RouteResult,
    create_client,
)


class CliTests(unittest.TestCase):
    @patch("model_router.cli.route_prompt")
    def test_cli_defaults_to_openai_decisions(self, route_prompt):
        route_prompt.return_value = RouteResult(
            model="gpt-6.2-sol",
            response="Hello!",
        )
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            exit_code = main(["Say hello"])

        self.assertEqual(exit_code, 0)
        route_prompt.assert_called_once_with("Say hello", decision_provider="openai")
        self.assertEqual(
            json.loads(output.getvalue()),
            {"model": "gpt-6.2-sol", "response": "Hello!"},
        )

    def test_cli_accepts_all_decision_providers(self):
        for provider in ("openai", "typesafe", "clef"):
            with self.subTest(provider=provider):
                with patch("model_router.cli.route_prompt") as route_prompt:
                    route_prompt.return_value = RouteResult(
                        model="gpt-6.2-sol",
                        response="Hello!",
                    )

                    with contextlib.redirect_stdout(io.StringIO()):
                        exit_code = main(
                            [
                                "--decision-provider",
                                provider,
                                "Say hello",
                            ]
                        )

                self.assertEqual(exit_code, 0)
                route_prompt.assert_called_once_with(
                    "Say hello",
                    decision_provider=provider,
                )

    def test_cli_decision_only_accepts_all_decision_providers(self):
        for provider in ("openai", "typesafe", "clef"):
            with self.subTest(provider=provider):
                output = io.StringIO()
                with patch(
                    "model_router.cli.select_model_for_prompt",
                    return_value="gpt-6.2-sol",
                ) as select_model, patch(
                    "model_router.cli.route_prompt"
                ) as route_prompt:
                    with contextlib.redirect_stdout(output):
                        exit_code = main(
                            [
                                "--decision-only",
                                "--decision-provider",
                                provider,
                                "Say hello",
                            ]
                        )

                self.assertEqual(exit_code, 0)
                select_model.assert_called_once_with(
                    "Say hello",
                    decision_provider=provider,
                )
                route_prompt.assert_not_called()
                self.assertEqual(
                    json.loads(output.getvalue()),
                    {"model": "gpt-6.2-sol"},
                )

    def test_cli_rejects_unsupported_decision_provider(self):
        error_output = io.StringIO()
        with patch("model_router.cli.route_prompt") as route_prompt:
            with contextlib.redirect_stderr(error_output):
                with self.assertRaises(SystemExit) as exit_error:
                    main(["--decision-provider", "anthropic", "Say hello"])

        self.assertEqual(exit_error.exception.code, 2)
        self.assertIn("invalid choice", error_output.getvalue())
        route_prompt.assert_not_called()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_client_reads_api_key_from_environment(self):
        self.assertEqual(create_client().api_key, "test-key")

    def test_cli_reports_routing_failures_without_response_output(self):
        for error in (
            ModelSelectionError("model selection failed"),
            ResponseGenerationError("response generation failed"),
        ):
            with self.subTest(error=type(error).__name__):
                output = io.StringIO()
                error_output = io.StringIO()
                with patch("model_router.cli.route_prompt", side_effect=error):
                    with contextlib.redirect_stdout(output):
                        with contextlib.redirect_stderr(error_output):
                            exit_code = main(["Say hello"])

                self.assertEqual(exit_code, 1)
                self.assertEqual(output.getvalue(), "")
                self.assertIn(str(error), error_output.getvalue())

    def test_cli_reports_decision_only_selection_failure(self):
        output = io.StringIO()
        error_output = io.StringIO()
        with patch(
            "model_router.cli.select_model_for_prompt",
            side_effect=ModelSelectionError("model selection failed"),
        ), patch("model_router.cli.route_prompt") as route_prompt:
            with contextlib.redirect_stdout(output):
                with contextlib.redirect_stderr(error_output):
                    exit_code = main(["--decision-only", "Say hello"])

        self.assertEqual(exit_code, 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("model selection failed", error_output.getvalue())
        route_prompt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
