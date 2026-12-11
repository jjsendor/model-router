import argparse
import json
import sys

from .router import (
    ModelSelectionError,
    ResponseGenerationError,
    route_prompt,
    select_model_for_prompt,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Route a prompt to an OpenAI model.")
    parser.add_argument("prompt", help="Prompt to route and answer")
    parser.add_argument(
        "--decision-only",
        action="store_true",
        help="Select and return a model without generating a response",
    )
    parser.add_argument(
        "--decision-provider",
        choices=("openai", "typesafe", "clef"),
        default="openai",
        help="Provider used to select the OpenAI response model (default: openai)",
    )
    args = parser.parse_args(argv)

    try:
        if args.decision_only:
            result = {
                "model": select_model_for_prompt(
                    args.prompt,
                    decision_provider=args.decision_provider,
                )
            }
        else:
            route_result = route_prompt(
                args.prompt,
                decision_provider=args.decision_provider,
            )
            result = {
                "model": route_result.model,
                "response": route_result.response,
            }
    except (ModelSelectionError, ResponseGenerationError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
