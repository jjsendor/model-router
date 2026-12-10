from dataclasses import dataclass

from openai import OpenAI, OpenAIError
from typesafe_sdk import Choice, TypeSafeClient, TypeSafeError


DECISION_MODEL = "gpt-6-luna"
MODEL_CHOICES = (
    {
        "value": "gpt-6.2-astra",
        "description": "Complex reasoning and coding work",
    },
    {
        "value": "gpt-6.2-sol",
        "description": "General-purpose work",
    },
    {
        "value": "gpt-6-luna",
        "description": "Cost-sensitive, high-volume work",
    },
)
AVAILABLE_MODELS = frozenset(choice["value"] for choice in MODEL_CHOICES)


@dataclass(frozen=True)
class RouteResult:
    model: str
    response: str


class ModelSelectionError(RuntimeError):
    pass


def create_client() -> OpenAI:
    return OpenAI()


def create_typesafe_client() -> TypeSafeClient:
    return TypeSafeClient(model="jev-latest")


def select_model(prompt: str, client: OpenAI) -> str:
    try:
        decision = client.decisions.create(
            model=DECISION_MODEL,
            input=prompt,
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
    except OpenAIError as error:
        raise ModelSelectionError(f"Decisions API request failed: {error}") from error

    answer = next(
        (
            item
            for item in decision.answers
            if item.name == "response_model" and item.type == "choice"
        ),
        None,
    )
    if answer is None or not isinstance(answer.choice, str):
        raise ModelSelectionError("The Decisions API did not return a model choice.")
    if answer.choice not in AVAILABLE_MODELS:
        raise ModelSelectionError("The Decisions API returned an unavailable model.")
    return answer.choice


def select_model_with_typesafe(prompt: str, client: TypeSafeClient) -> str:
    decision = client.system_one(
        state=prompt,
        questions={
            "response_model": Choice(
                instructions=(
                    "Choose the best OpenAI response model for this prompt. Use "
                    "Astra for complex reasoning or coding, Sol for general-purpose "
                    "work, and Luna for cost-sensitive or high-volume work."
                ),
                criteria={
                    choice["value"]: choice["description"]
                    for choice in MODEL_CHOICES
                },
            )
        },
    )
    answer = decision.choices.get("response_model")
    if answer is None or not isinstance(answer.choice, str):
        raise ModelSelectionError("TypeSafe Jev did not return a model choice.")
    if answer.choice not in AVAILABLE_MODELS:
        raise ModelSelectionError("TypeSafe Jev returned an unavailable model.")
    return answer.choice


class ResponseGenerationError(RuntimeError):
    pass


def route_prompt(
    prompt: str,
    client: OpenAI | None = None,
    *,
    decision_provider: str = "openai",
    typesafe_client_factory=create_typesafe_client,
) -> RouteResult:
    try:
        client = client or create_client()
    except OpenAIError as error:
        raise ModelSelectionError(f"OpenAI client setup failed: {error}") from error

    if decision_provider == "openai":
        model = select_model(prompt, client)
    elif decision_provider == "typesafe":
        try:
            with typesafe_client_factory() as typesafe_client:
                model = select_model_with_typesafe(prompt, typesafe_client)
        except TypeSafeError as error:
            raise ModelSelectionError(f"TypeSafe Jev request failed: {error}") from error
    else:
        raise ModelSelectionError(
            f"Unsupported decision provider: {decision_provider}"
        )

    try:
        response = client.responses.create(model=model, input=prompt)
    except OpenAIError as error:
        raise ResponseGenerationError(f"Responses API request failed: {error}") from error

    return RouteResult(model=model, response=response.output_text)
