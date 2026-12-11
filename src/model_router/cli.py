import argparse
import json
import sys

from .router import ModelSelectionError, ResponseGenerationError, route_prompt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Route a prompt to an OpenAI model.")
    parser.add_argument("prompt", help="Prompt to route and answer")
    parser.add_argument(
        "--decision-provider",
        choices=("openai", "typesafe", "clef"),
        default="openai",
        help="Provider used to select the OpenAI response model (default: openai)",
    )
    args = parser.parse_args(argv)

    try:
        result = route_prompt(args.prompt, decision_provider=args.decision_provider)
    except (ModelSelectionError, ResponseGenerationError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(json.dumps({"model": result.model, "response": result.response}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
