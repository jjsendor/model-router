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
    def test_cli_accepts_prompt_and_prints_model_with_response(self, route_prompt):
        route_prompt.return_value = RouteResult(
            model="gpt-6.2-sol",
            response="Hello!",
        )
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            exit_code = main(["Say hello"])

        self.assertEqual(exit_code, 0)
        route_prompt.assert_called_once_with("Say hello")
        self.assertEqual(
            json.loads(output.getvalue()),
            {"model": "gpt-6.2-sol", "response": "Hello!"},
        )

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


if __name__ == "__main__":
    unittest.main()
