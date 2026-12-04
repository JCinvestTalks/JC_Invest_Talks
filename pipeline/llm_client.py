"""Shared LLM client supporting Vertex AI Express Mode (AQ. key), Gemini (AIza), OpenAI-compatible, and GitHub Models."""

from __future__ import annotations

import json
import logging
from typing import Any

import requests

from pipeline import settings

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 45.0
GITHUB_MODELS_TIMEOUT_SECONDS = 60.0
OPENROUTER_TIMEOUT_SECONDS = 90.0
DEEPSEEK_TIMEOUT_SECONDS = 90.0
DEFAULT_MAX_TOKENS = 2500
DEEPSEEK_MAX_TOKENS = 4000
OPENROUTER_MAX_TOKENS = 8000
GITHUB_MODELS_SECONDARY_BASE_URL = "https://models.inference.ai.azure.com"


def resolve_provider(provider_override: str | None = None) -> str:
    """Resolve the active LLM provider based on LLM_PROVIDER and available credentials.

    Priority when LLM_PROVIDER == 'auto':
      1. DEEPSEEK_API_KEY is set -> 'deepseek' (fastest & strongest HK Traditional Chinese prose)
      2. OPENROUTER_API_KEY is set OR OPENAI_API_KEY starts with 'sk-or-' -> 'openrouter'
      3. GROQ_API_KEY is set OR OPENAI_API_KEY starts with 'gsk_' -> 'groq'
      4. OPENAI_API_KEY is set -> 'openai_compat'
      5. GEMINI_API_KEY starts with 'AQ.' -> 'vertex_express' (Google Vertex AI Express Mode)
      6. GEMINI_API_KEY starts with 'AIza' -> 'gemini' (Google AI Studio)
      7. GITHUB_TOKEN is set -> 'github_models'
      8. Otherwise raise a clear RuntimeError (never logs or prints secrets).
    """
    configured = (provider_override or settings.LLM_PROVIDER or "auto").strip().lower()
    if configured in ("deepseek", "openrouter", "groq", "vertex_express", "github_models", "gemini"):
        return configured
    if configured in ("openai_compat", "openai"):
        return "openai_compat"
    if configured != "auto":
        raise ValueError(
            f"Unsupported LLM_PROVIDER='{configured}'. "
            "Expected: 'auto', 'deepseek', 'openrouter', 'groq', 'openai_compat', 'vertex_express', 'gemini', or 'github_models'."
        )

    if settings.DEEPSEEK_API_KEY:
        return "deepseek"
    if settings.OPENROUTER_API_KEY or settings.OPENAI_API_KEY.startswith("sk-or-"):
        return "openrouter"
    if settings.GROQ_API_KEY or settings.OPENAI_API_KEY.startswith("gsk_"):
        return "groq"
    if settings.OPENAI_API_KEY:
        return "openai_compat"
    if settings.GEMINI_API_KEY.startswith("AQ."):
        return "vertex_express"
    if settings.GEMINI_API_KEY.startswith("AIza"):
        return "gemini"
    if settings.GITHUB_TOKEN:
        return "github_models"

    raise RuntimeError(
        "No valid LLM credentials found. Configure DEEPSEEK_API_KEY, OPENROUTER_API_KEY ('sk-or-v1-...'), "
        "GROQ_API_KEY ('gsk_...'), OPENAI_API_KEY, GEMINI_API_KEY ('AQ.' or 'AIza...'), or GITHUB_TOKEN."
    )


def _extract_choice_content_from_dict(data: dict[str, Any], model: str) -> str:
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(
            f"LLM returned no choices for model={model} (keys={sorted(data.keys())})."
        )
    message = choices[0].get("message") or {}
    content = (message.get("content") or "").strip()
    if not content:
        finish_reason = choices[0].get("finish_reason")
        raise RuntimeError(
            f"LLM returned empty content for model={model} (finish_reason={finish_reason!r})."
        )
    return content


def _safe_response_summary(response: Any) -> str:
    """Return a concise, secret-free diagnostic summary of an OpenAI-compatible response."""
    if response is None:
        return "response=None"
    if isinstance(response, str):
        return f"type=str, snippet={response[:200]!r}"
    if isinstance(response, dict):
        return f"type=dict, keys={sorted(response.keys())}"
    parts: list[str] = [f"type={type(response).__name__}"]
    for attr in ("id", "model", "object", "error"):
        val = getattr(response, attr, None)
        if val is not None:
            parts.append(f"{attr}={val!r}")
    choices = getattr(response, "choices", None)
    if choices is None:
        parts.append("choices=None")
    else:
        parts.append(f"choices_len={len(choices)}")
        if choices:
            fr = getattr(choices[0], "finish_reason", None)
            if fr is not None:
                parts.append(f"finish_reason={fr!r}")
    return ", ".join(parts)


def _call_openai_compatible(
    client: Any,
    *,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    json_mode: bool,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> str:
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(**kwargs)

    # Defensively parse raw JSON strings (e.g. when OpenAI SDK receives non-exact Content-Type)
    if isinstance(response, str):
        try:
            parsed = json.loads(response)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"LLM returned non-JSON string for model={model}: {response[:200]!r}"
            ) from exc
        if isinstance(parsed, dict):
            return _extract_choice_content_from_dict(parsed, model)
        raise RuntimeError(
            f"LLM returned unexpected JSON payload for model={model}: {response[:200]!r}"
        )

    if isinstance(response, dict):
        return _extract_choice_content_from_dict(response, model)

    choices = getattr(response, "choices", None) or []
    if not choices:
        raise RuntimeError(
            f"LLM returned no choices for model={model} ({_safe_response_summary(response)})."
        )
    content = getattr(choices[0].message, "content", None) or ""
    text = content.strip()
    if not text:
        raise RuntimeError(
            f"LLM returned empty content for model={model} ({_safe_response_summary(response)})."
        )
    return text


def _build_github_model_candidates(model_override: str | None) -> list[str]:
    raw = [model_override or settings.GITHUB_MODELS_MODEL, *settings.GITHUB_MODELS_FALLBACKS]
    seen: set[str] = set()
    ordered: list[str] = []
    for m in raw:
        name = (m or "").strip()
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def _call_github_models_http(
    *,
    token: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    json_mode: bool,
    model_override: str | None = None,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> str:
    """Call GitHub Models /chat/completions directly via requests.post with model & endpoint fallbacks."""
    primary_base = settings.GITHUB_MODELS_BASE_URL.rstrip("/")
    base_urls = [primary_base]
    if GITHUB_MODELS_SECONDARY_BASE_URL not in base_urls:
        base_urls.append(GITHUB_MODELS_SECONDARY_BASE_URL)

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    candidates = _build_github_model_candidates(model_override)
    errors: list[str] = []

    for base_url in base_urls:
        url = f"{base_url}/chat/completions"
        is_azure = "inference.ai.azure.com" in base_url
        for candidate in candidates:
            model_name = candidate.split("/", 1)[-1] if is_azure and "/" in candidate else candidate
            payload: dict[str, Any] = {
                "model": model_name,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            try:
                resp = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=GITHUB_MODELS_TIMEOUT_SECONDS,
                )
                if resp.status_code >= 400:
                    raise RuntimeError(
                        f"HTTP {resp.status_code} for {model_name} at {base_url}: {resp.text[:300]}"
                    )
                if not (resp.text or "").strip():
                    raise RuntimeError(
                        f"HTTP {resp.status_code} empty body (0 bytes) for {model_name} at {base_url}"
                    )
                try:
                    data = resp.json()
                except Exception as exc:
                    raise RuntimeError(
                        f"HTTP {resp.status_code} non-JSON body for {model_name} at {base_url}: {resp.text[:200]!r}"
                    ) from exc
                if not isinstance(data, dict):
                    raise RuntimeError(
                        f"Unexpected JSON type {type(data).__name__} for {model_name}: {resp.text[:200]}"
                    )
                return _extract_choice_content_from_dict(data, model_name)
            except Exception as exc:
                msg = f"{model_name}@{base_url}: {exc}"
                errors.append(msg)
                logger.warning(
                    "GitHub Models attempt failed (%s); trying next fallback if available.", msg
                )

    raise RuntimeError("All GitHub Models candidates failed: " + " | ".join(errors))


def _call_gemini(
    client: Any,
    *,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    json_mode: bool,
) -> str:
    try:
        from google.genai import types

        cfg_kwargs: dict[str, Any] = {
            "system_instruction": system_prompt,
            "temperature": temperature,
        }
        if json_mode:
            cfg_kwargs["response_mime_type"] = "application/json"
        gen_config: Any = types.GenerateContentConfig(**cfg_kwargs)
    except ImportError:
        gen_config = {"system_instruction": system_prompt, "temperature": temperature}

    response = client.models.generate_content(
        model=model,
        contents=user_prompt,
        config=gen_config,
    )
    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise RuntimeError(f"Gemini returned empty text for model={model}.")
    return text


def _call_deepseek_http(
    *,
    api_key: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    json_mode: bool,
    model_override: str | None = None,
    max_tokens: int = DEEPSEEK_MAX_TOKENS,
) -> str:
    """Call DeepSeek OpenAI-compatible /chat/completions via requests.post."""
    url = f"{settings.DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    model = model_override or settings.DEEPSEEK_MODEL
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    resp = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=DEEPSEEK_TIMEOUT_SECONDS,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"HTTP {resp.status_code} for {model} (DeepSeek): {resp.text[:300]}")
    data = resp.json()
    if not isinstance(data, dict):
        raise RuntimeError(f"Unexpected JSON type {type(data).__name__} for {model}: {resp.text[:200]}")
    return _extract_choice_content_from_dict(data, model)


def _build_openrouter_model_candidates(model_override: str | None) -> list[str]:
    raw = [model_override or settings.OPENROUTER_MODEL, *settings.OPENROUTER_FALLBACKS]
    seen: set[str] = set()
    ordered: list[str] = []
    for m in raw:
        name = (m or "").strip()
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def _call_openrouter_http(
    *,
    api_key: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    json_mode: bool,
    model_override: str | None = None,
    max_tokens: int = OPENROUTER_MAX_TOKENS,
) -> str:
    """Call OpenRouter /chat/completions via requests.post with reasoning cap, HTTP 400 retry, and 3x dynamic retries."""
    url = f"{settings.OPENROUTER_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": settings.SITE_URL,
        "X-Title": "JC Invest Talks",
    }
    candidates = _build_openrouter_model_candidates(model_override)
    # Expand openrouter/free to 3 attempts so dynamic routing recovers from reasoning-length or rate-limit hits
    attempts_plan: list[str] = []
    for candidate in candidates:
        if candidate == "openrouter/free":
            attempts_plan.extend(["openrouter/free", "openrouter/free", "openrouter/free"])
        else:
            attempts_plan.append(candidate)

    errors: list[str] = []

    for idx, candidate in enumerate(attempts_plan, start=1):
        base_payload: dict[str, Any] = {
            "model": candidate,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        payload = dict(base_payload)
        payload["reasoning"] = {"effort": "low"}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            resp = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=OPENROUTER_TIMEOUT_SECONDS,
            )
            # Some free models reject 'reasoning' or 'response_format' with HTTP 400 -> retry once without them
            if resp.status_code == 400:
                logger.warning(
                    "OpenRouter %s (attempt %d) returned HTTP 400 with reasoning/response_format; retrying with minimal payload.",
                    candidate,
                    idx,
                )
                resp = requests.post(
                    url,
                    headers=headers,
                    json=base_payload,
                    timeout=OPENROUTER_TIMEOUT_SECONDS,
                )
            if resp.status_code >= 400:
                raise RuntimeError(
                    f"HTTP {resp.status_code} for {candidate}: {resp.text[:300]}"
                )
            data = resp.json()
            if not isinstance(data, dict):
                raise RuntimeError(
                    f"Unexpected JSON type {type(data).__name__} for {candidate}: {resp.text[:200]}"
                )
            return _extract_choice_content_from_dict(data, candidate)
        except Exception as exc:
            msg = f"{candidate}#{idx}: {exc}"
            errors.append(msg)
            logger.warning("OpenRouter attempt failed (%s); trying next attempt/fallback if available.", msg)

    raise RuntimeError("All OpenRouter attempts failed: " + " | ".join(errors))


def _build_groq_model_candidates(model_override: str | None) -> list[str]:
    raw = [model_override or settings.GROQ_MODEL, *settings.GROQ_FALLBACKS]
    seen: set[str] = set()
    ordered: list[str] = []
    for m in raw:
        name = (m or "").strip()
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def _call_groq_http(
    *,
    api_key: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    json_mode: bool,
    model_override: str | None = None,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> str:
    """Call Groq OpenAI-compatible /chat/completions via requests.post with model fallback chain."""
    url = f"{settings.GROQ_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    candidates = _build_groq_model_candidates(model_override)
    errors: list[str] = []

    for candidate in candidates:
        payload: dict[str, Any] = {
            "model": candidate,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            resp = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=GITHUB_MODELS_TIMEOUT_SECONDS,
            )
            if resp.status_code >= 400:
                raise RuntimeError(
                    f"HTTP {resp.status_code} for {candidate}: {resp.text[:300]}"
                )
            data = resp.json()
            if not isinstance(data, dict):
                raise RuntimeError(
                    f"Unexpected JSON type {type(data).__name__} for {candidate}: {resp.text[:200]}"
                )
            return _extract_choice_content_from_dict(data, candidate)
        except Exception as exc:
            msg = f"{candidate}: {exc}"
            errors.append(msg)
            logger.warning("Groq attempt failed (%s); trying next fallback if available.", msg)

    raise RuntimeError("All Groq models failed: " + " | ".join(errors))


def _call_vertex_express(
    *,
    api_key: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    json_mode: bool,
    model_override: str | None = None,
) -> str:
    """Call Google Vertex AI Express Mode (AQ. API key) with gemini-2.5-flash -> gemini-2.0-flash fallback."""
    from google import genai

    client = genai.Client(vertexai=True, api_key=api_key)
    primary = model_override or settings.WRITER_MODEL or "gemini-2.5-flash"
    candidates: list[str] = [primary]
    if "gemini-2.0-flash" not in candidates:
        candidates.append("gemini-2.0-flash")

    errors: list[str] = []
    for candidate in candidates:
        try:
            return _call_gemini(
                client,
                model=candidate,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                json_mode=json_mode,
            )
        except Exception as exc:
            msg = f"{candidate}: {exc}"
            errors.append(msg)
            logger.warning("Vertex AI Express attempt failed (%s); trying fallback if available.", msg)

    raise RuntimeError("All Vertex AI Express models failed: " + " | ".join(errors))


def generate_text(
    system_prompt: str,
    user_prompt: str,
    *,
    temperature: float = 0.4,
    json_mode: bool = False,
    model_override: str | None = None,
    provider: str | None = None,
    client: Any | None = None,
    api_key: str | None = None,
) -> str:
    """Generate text via resolved LLM provider (Vertex Express, Gemini, OpenAI-compatible, or GitHub Models).

    Never prints or logs API keys/tokens. Supports injecting a mock ``client`` for unit tests.
    """
    if client is not None:
        if hasattr(client, "chat") and hasattr(client.chat, "completions"):
            return _call_openai_compatible(
                client,
                model=model_override or settings.GITHUB_MODELS_MODEL,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                json_mode=json_mode,
            )
        if hasattr(client, "models") and hasattr(client.models, "generate_content"):
            return _call_gemini(
                client,
                model=model_override or settings.WRITER_MODEL,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                json_mode=json_mode,
            )
        raise TypeError("Injected client must expose either .chat.completions or .models.generate_content.")

    active_provider = resolve_provider(provider)

    if active_provider == "deepseek":
        key = api_key if api_key is not None else settings.DEEPSEEK_API_KEY
        if not key:
            raise RuntimeError("DEEPSEEK_API_KEY is required when LLM_PROVIDER='deepseek'.")
        try:
            return _call_deepseek_http(
                api_key=key,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                json_mode=json_mode,
                model_override=model_override,
            )
        except Exception as exc:
            openrouter_key = settings.OPENROUTER_API_KEY or (
                settings.OPENAI_API_KEY if settings.OPENAI_API_KEY.startswith("sk-or-") else ""
            )
            if openrouter_key:
                logger.warning(
                    "DeepSeek call failed (%s); automatically falling back to OpenRouter.", exc
                )
                return _call_openrouter_http(
                    api_key=openrouter_key,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    json_mode=json_mode,
                    model_override=None,
                )
            raise

    if active_provider == "openrouter":
        key = api_key if api_key is not None else (settings.OPENROUTER_API_KEY or settings.OPENAI_API_KEY)
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY ('sk-or-v1-...') is required when LLM_PROVIDER='openrouter'.")
        return _call_openrouter_http(
            api_key=key,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            json_mode=json_mode,
            model_override=model_override,
        )

    if active_provider == "groq":
        key = api_key if api_key is not None else (settings.GROQ_API_KEY or settings.OPENAI_API_KEY)
        if not key:
            raise RuntimeError("GROQ_API_KEY ('gsk_...') is required when LLM_PROVIDER='groq'.")
        return _call_groq_http(
            api_key=key,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            json_mode=json_mode,
            model_override=model_override,
        )

    if active_provider == "vertex_express":
        key = api_key if api_key is not None else settings.GEMINI_API_KEY
        if not key:
            raise RuntimeError("GEMINI_API_KEY ('AQ....') is required when LLM_PROVIDER='vertex_express'.")
        return _call_vertex_express(
            api_key=key,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            json_mode=json_mode,
            model_override=model_override,
        )

    if active_provider == "gemini":
        key = api_key if api_key is not None else settings.GEMINI_API_KEY
        if not key:
            raise RuntimeError("GEMINI_API_KEY (starting with 'AIza') is required when LLM_PROVIDER='gemini'.")
        from google import genai

        gm_client = genai.Client(api_key=key)
        return _call_gemini(
            gm_client,
            model=model_override or settings.WRITER_MODEL,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            json_mode=json_mode,
        )

    if active_provider == "openai_compat":
        key = api_key if api_key is not None else settings.OPENAI_API_KEY
        if not key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER='openai_compat'.")
        from openai import OpenAI

        oa_client = OpenAI(
            base_url=settings.LLM_BASE_URL or None,
            api_key=key,
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        return _call_openai_compatible(
            oa_client,
            model=model_override or settings.OPENAI_MODEL,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            json_mode=json_mode,
        )

    if active_provider == "github_models":
        token = api_key if api_key is not None else settings.GITHUB_TOKEN
        if not token:
            raise RuntimeError(
                "GITHUB_TOKEN is required for GitHub Models. "
                "Ensure 'permissions: models: read' and 'GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}' are set."
            )
        return _call_github_models_http(
            token=token,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            json_mode=json_mode,
            model_override=model_override,
        )

    raise ValueError(f"Unexpected resolved LLM provider: {active_provider}")
