"""LLM providers (the "G" in RAG): turn retrieved lesson text into a short answer.

One small interface, two implementations, chosen by LLM_PROVIDER in .env:

    anthropic -> Anthropic Claude API   (needs ANTHROPIC_API_KEY)
    ollama    -> a local Ollama server  (needs OLLAMA_URL)
    none      -> no LLM at all

Every failure (no key, no network, wrong model name, timeout, rate limit) is
turned into one exception, LLMUnavailable. The tutor pipeline catches it and
falls back to showing the lesson text, so a demo never breaks.
"""

import logging
from typing import Protocol

import anthropic
import httpx

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

# Short timeouts: in a live demo a quick fallback beats a long wait.
ANTHROPIC_TIMEOUT_SECONDS = 25.0
OLLAMA_TIMEOUT_SECONDS = 90.0   # a local model may need to load into memory first
MAX_ANSWER_TOKENS = 1500        # leaves room for the model's thinking plus 2-5 sentences


class LLMUnavailable(Exception):
    """The LLM could not produce an answer. The caller should use the offline fallback."""


class LLMProvider(Protocol):
    name: str

    def generate(self, system: str, prompt: str) -> str:
        """Return the model's answer, or raise LLMUnavailable."""
        ...


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, model: str) -> None:
        self._model = model
        self._client = anthropic.Anthropic(
            api_key=api_key, timeout=ANTHROPIC_TIMEOUT_SECONDS, max_retries=1
        )

    def generate(self, system: str, prompt: str) -> str:
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=MAX_ANSWER_TOKENS,
                # A short factual answer from given text does not need deep reasoning.
                output_config={"effort": "low"},
                system=system,
                messages=[{"role": "user", "content": prompt}],
            )
        except anthropic.AuthenticationError as error:
            raise LLMUnavailable("Anthropic rejected the API key (check ANTHROPIC_API_KEY)") from error
        except anthropic.NotFoundError as error:
            raise LLMUnavailable(f"Anthropic does not know the model {self._model!r} (check LLM_MODEL)") from error
        except anthropic.RateLimitError as error:
            raise LLMUnavailable("Anthropic rate limit reached") from error
        except anthropic.APIStatusError as error:
            raise LLMUnavailable(f"Anthropic API error {error.status_code}") from error
        except anthropic.APIConnectionError as error:
            raise LLMUnavailable("Could not reach the Anthropic API (network down?)") from error

        if response.stop_reason == "refusal":
            raise LLMUnavailable("The model declined to answer")

        # response.content is a list of blocks (thinking, text, ...). Keep the text.
        text = "".join(block.text for block in response.content if block.type == "text").strip()
        if not text:
            raise LLMUnavailable("The model returned an empty answer")
        return text


class OllamaProvider:
    name = "ollama"

    def __init__(self, base_url: str, model: str) -> None:
        self._url = base_url.rstrip("/") + "/api/chat"
        self._model = model

    def generate(self, system: str, prompt: str) -> str:
        payload = {
            "model": self._model,
            "stream": False,
            "options": {"temperature": 0.2},  # low = stick to the lesson text
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        try:
            response = httpx.post(self._url, json=payload, timeout=OLLAMA_TIMEOUT_SECONDS)
            response.raise_for_status()
            text = response.json()["message"]["content"].strip()
        except httpx.HTTPStatusError as error:
            raise LLMUnavailable(
                f"Ollama returned {error.response.status_code} (is the model {self._model!r} pulled?)"
            ) from error
        except httpx.HTTPError as error:
            raise LLMUnavailable(f"Could not reach Ollama at {self._url}") from error
        except (KeyError, ValueError) as error:
            raise LLMUnavailable("Ollama sent a reply in an unexpected format") from error

        if not text:
            raise LLMUnavailable("Ollama returned an empty answer")
        return text


def build_provider(settings: Settings) -> LLMProvider | None:
    """Pick the provider from settings. None means offline mode."""
    if settings.provider == "anthropic":
        if not settings.anthropic_api_key:
            logger.warning("LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is empty: tutor runs in offline mode")
            return None
        return AnthropicProvider(settings.anthropic_api_key, settings.llm_model)
    if settings.provider == "ollama":
        return OllamaProvider(settings.ollama_url, settings.llm_model)
    return None


def get_llm_provider() -> LLMProvider | None:
    """FastAPI dependency. Tests replace this with a fake provider."""
    return build_provider(get_settings())
