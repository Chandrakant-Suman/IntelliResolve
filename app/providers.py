import json
import logging
import time

import httpx
from pydantic import BaseModel

from app.config import Settings
from app.events import event
from app.store import Store


class Unavailable(RuntimeError):
    pass


class Providers:
    def __init__(self, cfg: Settings, store: Store, transport=None):
        self.cfg = cfg
        self.store = store
        self.transport = transport
        self.attempts = []
        self.provider = None
        self.tokens = None

    def generate[T: BaseModel](self, prompt: str, schema: type[T]) -> T:
        cfg = self.cfg
        if not cfg.free_tier_confirmed:
            raise Unavailable("Live models disabled. Confirm free access first.")
        self.attempts.clear()
        self.provider = self.tokens = None
        prompt += "\nReturn only JSON matching " + json.dumps(
            schema.model_json_schema()
        )
        for name, base in [
            ("gemini", "https://generativelanguage.googleapis.com/v1beta/"),
            ("groq", "https://api.groq.com/openai/v1/"),
        ]:
            key = getattr(cfg, name + "_api_key")
            if not key:
                continue
            model = getattr(cfg, name + "_model")
            google = name == "gemini"
            secret = key.get_secret_value()
            headers = (
                {"x-goog-api-key": secret}
                if google
                else {"Authorization": "Bearer " + secret}
            )
            path = f"models/{model}"
            body = (
                {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"},
                }
                if google
                else {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"},
                }
            )
            with httpx.Client(
                base_url=base,
                headers=headers,
                timeout=cfg.llm_timeout,
                transport=self.transport,
            ) as client:
                for attempt in range(cfg.max_retries + 1):
                    if not self.store.reserve(cfg.daily_requests):
                        raise Unavailable("Daily budget reached. Resume tomorrow.")
                    self.attempts.append(name)
                    stage = "model_lookup"
                    try:
                        catalog = not google and "/" in model
                        info = (
                            client.get("models" if catalog else path)
                            .raise_for_status()
                            .json()
                        )
                        if catalog:
                            info = next(
                                (
                                    row
                                    for row in info["data"]
                                    if row["id"] == model and row.get("active", True)
                                ),
                                {},
                            )
                        if (
                            google
                            and "generateContent"
                            not in info["supportedGenerationMethods"]
                        ):
                            break
                        if not google and info.get("id") != model:
                            break
                        stage = "generation"
                        result = (
                            client.post(
                                path + ":generateContent"
                                if google
                                else "chat/completions",
                                json=body,
                            )
                            .raise_for_status()
                            .json()
                        )
                        tokens = (
                            result.get("usageMetadata", {}).get("totalTokenCount")
                            if google
                            else result.get("usage", {}).get("total_tokens")
                        )
                        event(
                            "provider_response",
                            provider=name,
                            tokens=tokens,
                            attempt=attempt,
                        )
                        raw = (
                            result["candidates"][0]["content"]["parts"][0]["text"]
                            if google
                            else result["choices"][0]["message"]["content"]
                        )
                        stage = "validation"
                        output = schema.model_validate_json(raw)
                        self.provider = name
                        self.tokens = tokens
                        return output
                    except (
                        httpx.HTTPError,
                        ValueError,
                        KeyError,
                        TypeError,
                        IndexError,
                        AttributeError,
                    ) as exc:
                        status = (
                            exc.response.status_code
                            if isinstance(exc, httpx.HTTPStatusError)
                            else 0
                        )
                        event(
                            f"provider_error_{stage}",
                            logging.WARNING,
                            provider=name,
                            status=status,
                            attempt=attempt,
                        )
                        if 400 <= status < 500:
                            break
                        if attempt < cfg.max_retries:
                            time.sleep(2**attempt)
                event("provider_unavailable", logging.WARNING, provider=name)
        raise Unavailable("No model available. Check configuration or retry later.")
