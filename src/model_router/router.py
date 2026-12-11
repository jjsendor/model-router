import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable

from openai import OpenAI, OpenAIError
from typesafe_sdk import Choice, TypeSafeClient, TypeSafeError


DECISION_MODEL = "gpt-6-luna"
CLEF_MODEL = "@cf/cloudflare/clef"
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


def _urlopen_bytes(request: urllib.request.Request, timeout: float) -> bytes:
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def select_model_with_clef(
    prompt: str,
    http_request: Callable[[urllib.request.Request, float], bytes] | None = None,
) -> str:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    auth_token = os.environ.get("CLOUDFLARE_AUTH_TOKEN")
    missing_credentials = [
        name
        for name, value in (
            ("CLOUDFLARE_ACCOUNT_ID", account_id),
            ("CLOUDFLARE_AUTH_TOKEN", auth_token),
        )
        if not value
    ]
    if missing_credentials:
        raise ModelSelectionError(
            "Cloudflare Clef requires " + " and ".join(missing_credentials) + "."
        )

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{CLEF_MODEL}"
    )
    payload = {
        "model": "clef",
        "state": prompt,
        "questions": {
            "response_model": {
                "type": "choice",
                "instructions": (
                    "Choose the best OpenAI response model for this prompt. Use "
                    "Astra for complex reasoning or coding, Sol for general-purpose "
                    "work, and Luna for cost-sensitive or high-volume work."
                ),
                "criteria": {
                    choice["value"]: choice["description"]
                    for choice in MODEL_CHOICES
                },
            }
        },
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        response_body = (http_request or _urlopen_bytes)(request, 30)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ModelSelectionError(f"Cloudflare Clef request failed: {error}") from error

    try:
        response_data = json.loads(response_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ModelSelectionError(
            "Cloudflare Clef returned an invalid JSON response."
        ) from error

    if not isinstance(response_data, dict):
        raise ModelSelectionError("Cloudflare Clef returned an invalid response.")
    if response_data.get("success") is False:
        errors = response_data.get("errors")
        messages = [
            item["message"]
            for item in errors or []
            if isinstance(item, dict) and isinstance(item.get("message"), str)
        ]
        detail = "; ".join(messages) or "the request was unsuccessful"
        raise ModelSelectionError(f"Cloudflare Clef request failed: {detail}")

    result = response_data.get("result", response_data)
    answers = result.get("answers") if isinstance(result, dict) else None
    answer = answers.get("response_model") if isinstance(answers, dict) else None
    if (
        not isinstance(answer, dict)
        or answer.get("type") != "choice"
        or not isinstance(answer.get("choice"), str)
    ):
        raise ModelSelectionError("Cloudflare Clef did not return a model choice.")
    if answer["choice"] not in AVAILABLE_MODELS:
        raise ModelSelectionError("Cloudflare Clef returned an unavailable model.")
    return answer["choice"]


class ResponseGenerationError(RuntimeError):
    pass


def select_model_for_prompt(
    prompt: str,
    client: OpenAI | None = None,
    *,
    decision_provider: str = "openai",
    typesafe_client_factory=create_typesafe_client,
    clef_http_request: Callable[[urllib.request.Request, float], bytes] | None = None,
) -> str:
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
    elif decision_provider == "clef":
        model = select_model_with_clef(prompt, clef_http_request)
    else:
        raise ModelSelectionError(
            f"Unsupported decision provider: {decision_provider}"
        )

    return model


def route_prompt(
    prompt: str,
    client: OpenAI | None = None,
    *,
    decision_provider: str = "openai",
    typesafe_client_factory=create_typesafe_client,
    clef_http_request: Callable[[urllib.request.Request, float], bytes] | None = None,
) -> RouteResult:
    try:
        client = client or create_client()
    except OpenAIError as error:
        raise ModelSelectionError(f"OpenAI client setup failed: {error}") from error

    model = select_model_for_prompt(
        prompt,
        client,
        decision_provider=decision_provider,
        typesafe_client_factory=typesafe_client_factory,
        clef_http_request=clef_http_request,
    )

    try:
        response = client.responses.create(model=model, input=prompt)
    except OpenAIError as error:
        raise ResponseGenerationError(f"Responses API request failed: {error}") from error

    return RouteResult(model=model, response=response.output_text)
