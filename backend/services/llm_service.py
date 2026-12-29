import json
from pathlib import Path
from typing import Any, Callable, Dict, Optional
import jsonschema
from utils.responses import log_failure


class LLMServiceError(Exception):
    """Raised when an LLM call or JSON schema validation fails."""


STRUCTURE_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": [
        "title",
        "category",
        "target_audience",
        "recommended_template",
        "outline",
        "flowchart",
        "flashcards",
    ],
    "properties": {
        "title": {"type": "string", "minLength": 1},
        "category": {"type": "string", "minLength": 1},
        "target_audience": {"type": "string", "enum": ["student", "teacher", "general"]},
        "recommended_template": {"type": "string", "minLength": 1},
        "outline": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["heading", "points"],
                "properties": {
                    "heading": {"type": "string", "minLength": 1},
                    "points": {"type": "array", "items": {"type": "string"}},
                    "subsections": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["heading", "points"],
                            "properties": {
                                "heading": {"type": "string", "minLength": 1},
                                "points": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                    },
                },
            },
        },
        "flowchart": {
            "type": "object",
            "required": ["nodes", "edges"],
            "properties": {
                "nodes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["id", "label"],
                        "properties": {
                            "id": {"type": "string", "minLength": 1},
                            "label": {"type": "string", "minLength": 1},
                            "type": {"type": "string"},
                        },
                    },
                },
                "edges": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["from", "to"],
                        "properties": {
                            "from": {"type": "string", "minLength": 1},
                            "to": {"type": "string", "minLength": 1},
                            "label": {"type": "string"},
                        },
                    },
                },
            },
        },
        "flashcards": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["question", "answer"],
                "properties": {
                    "question": {"type": "string", "minLength": 1},
                    "answer": {"type": "string", "minLength": 1},
                },
            },
        },
    },
}


SIMPLIFY_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["reading_level", "simplified_outline"],
    "properties": {
        "reading_level": {"type": "string", "minLength": 1},
        "simplified_outline": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["heading", "points"],
                "properties": {
                    "heading": {"type": "string", "minLength": 1},
                    "points": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
    },
}

CLASSIFY_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "required": ["category", "target_audience", "recommended_template"],
    "properties": {
        "category": {
            "type": "string",
            "enum": [
                "lecture_notes",
                "lab_report",
                "study_guide",
                "lesson_plan",
                "summary",
                "other",
            ],
        },
        "target_audience": {
            "type": "string",
            "enum": ["student", "teacher", "general"],
        },
        "recommended_template": {"type": "string", "minLength": 1},
    },
}

CATEGORY_TEMPLATE_MAP: Dict[str, str] = {
    "lecture_notes": "lecture_outline",
    "lab_report": "lab_protocol",
    "study_guide": "study_cards",
    "lesson_plan": "lesson_handout",
    "summary": "executive_summary",
    "other": "general_notes",
}


def load_prompt_template(prompts_dir: str, filename: str) -> str:
    """Load a versioned prompt template from the /prompts directory."""
    prompt_path = Path(prompts_dir) / filename
    if not prompt_path.is_file():
        raise LLMServiceError(f"Prompt template not found: {filename}")
    return prompt_path.read_text(encoding="utf-8")


def _call_provider(prompt: str, config: Dict[str, Any]) -> str:
    """Invoke the configured LLM provider (Gemini, OpenAI, or Anthropic) and return raw text."""
    provider = (config.get("LLM_PROVIDER") or "gemini").lower()

    if provider == "gemini":
        api_key = config.get("GEMINI_API_KEY") or config.get("GOOGLE_API_KEY", "")
        if not api_key:
            raise LLMServiceError("GEMINI_API_KEY is not configured.")
        import requests

        primary_model = config.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
        fallback_models = [primary_model]
        for candidate in ("gemini-3.5-flash-lite", "gemini-flash-lite-latest"):
            if candidate not in fallback_models:
                fallback_models.append(candidate)

        last_error = None
        response = None
        for model in fallback_models:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent"
            )
            try:
                resp = requests.post(
                    url,
                    params={"key": api_key},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": 0.2,
                            "responseMimeType": "application/json",
                        },
                    },
                    timeout=30,
                )
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
                last_error = exc
                continue

            if resp.status_code in (429, 500, 502, 503, 504):
                last_error = LLMServiceError(
                    f"Gemini API error ({resp.status_code}): {resp.text[:200]}"
                )
                continue

            response = resp
            break

        if response is None:
            if isinstance(last_error, LLMServiceError):
                raise last_error
            raise LLMServiceError(
                "Gemini API timed out or was unreachable. Please try again in a moment."
            ) from last_error

        if not response.ok:
            raise LLMServiceError(
                f"Gemini API error ({response.status_code}): {response.text[:300]}"
            )
        payload = response.json()
        candidates = payload.get("candidates") or []
        if not candidates:
            raise LLMServiceError("Gemini returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))

    if provider == "anthropic":
        api_key = config.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise LLMServiceError("ANTHROPIC_API_KEY is not configured.")
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=config.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022"),
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text

    if provider == "openai":
        api_key = config.get("OPENAI_API_KEY", "")
        if not api_key:
            raise LLMServiceError("OPENAI_API_KEY is not configured.")
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=config.get("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""

    raise LLMServiceError(f"Unsupported LLM provider: {provider}")


def _parse_and_validate(raw_output: str, schema: Dict[str, Any]) -> Dict[str, Any]:
    """Parse JSON from LLM output and validate against the expected JSON schema."""
    cleaned = raw_output.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    parsed = json.loads(cleaned)
    jsonschema.validate(instance=parsed, schema=schema)
    return parsed


def _execute_json_prompt(
    prompt: str,
    schema: Dict[str, Any],
    config: Dict[str, Any],
    llm_caller: Optional[Callable[[str, Dict[str, Any]], str]] = None,
) -> Dict[str, Any]:
    """Call LLM and validate JSON; retry once with a stricter JSON-only instruction on failure."""
    caller = llm_caller or _call_provider
    log_file = config.get("LOG_FILE", "")

    try:
        raw_output = caller(prompt, config)
    except LLMServiceError:
        raise
    except Exception as exc:
        log_failure(log_file, type(exc).__name__, str(exc))
        raise LLMServiceError("LLM request failed.") from exc

    try:
        return _parse_and_validate(raw_output, schema)
    except (json.JSONDecodeError, jsonschema.ValidationError) as first_exc:
        log_failure(
            log_file,
            "LLMInvalidJSONFirstAttempt",
            f"Retrying with strict JSON instruction: {first_exc}",
        )

    strict_prompt = (
        f"{prompt}\n\n"
        "IMPORTANT: Your previous response was not valid JSON matching the required schema. "
        "Return ONLY valid JSON and nothing else — no prose, no markdown fences."
    )
    try:
        retry_output = caller(strict_prompt, config)
        return _parse_and_validate(retry_output, schema)
    except LLMServiceError:
        raise
    except (json.JSONDecodeError, jsonschema.ValidationError) as retry_exc:
        log_failure(log_file, "LLMInvalidJSONAfterRetry", str(retry_exc))
        raise LLMServiceError(
            "LLM returned invalid JSON after retry. Please try again."
        ) from retry_exc
    except Exception as exc:
        log_failure(log_file, type(exc).__name__, str(exc))
        raise LLMServiceError("LLM retry request failed.") from exc


def classify_document(
    raw_text: str,
    config: Dict[str, Any],
    prompt_version: str = "classify_v1.txt",
    llm_caller: Optional[Callable[[str, Dict[str, Any]], str]] = None,
) -> Dict[str, Any]:
    """Classify document type, target audience, and recommended template."""
    prompts_dir = config.get("PROMPTS_DIR", "")
    template = load_prompt_template(prompts_dir, prompt_version)
    prompt = template.replace("{{raw_text}}", raw_text)
    result = _execute_json_prompt(
        prompt, CLASSIFY_JSON_SCHEMA, config, llm_caller=llm_caller
    )
    category = result.get("category", "other")
    if category not in CATEGORY_TEMPLATE_MAP:
        category = "other"
    result["category"] = category
    result["recommended_template"] = result.get(
        "recommended_template"
    ) or CATEGORY_TEMPLATE_MAP[category]
    return result


def structure_text(
    raw_text: str,
    config: Dict[str, Any],
    prompt_version: str = "structure_v1.txt",
    llm_caller: Optional[Callable[[str, Dict[str, Any]], str]] = None,
) -> Dict[str, Any]:
    """Structure raw OCR text into outline, flowchart, flashcards, and classification."""
    prompts_dir = config.get("PROMPTS_DIR", "")
    template = load_prompt_template(prompts_dir, prompt_version)
    prompt = template.replace("{{raw_text}}", raw_text)
    result = _execute_json_prompt(
        prompt, STRUCTURE_JSON_SCHEMA, config, llm_caller=llm_caller
    )
    category = result.get("category", "other")
    if category not in CATEGORY_TEMPLATE_MAP:
        category = "other"
    result["category"] = category
    if not result.get("recommended_template"):
        result["recommended_template"] = CATEGORY_TEMPLATE_MAP[category]
    return result


def simplify_outline(
    outline: Any,
    reading_level: str,
    config: Dict[str, Any],
    prompt_version: str = "simplify_v1.txt",
    llm_caller: Optional[Callable[[str, Dict[str, Any]], str]] = None,
) -> Dict[str, Any]:
    """Rewrite an outline at the requested reading level."""
    prompts_dir = config.get("PROMPTS_DIR", "")
    template = load_prompt_template(prompts_dir, prompt_version)
    outline_str = outline if isinstance(outline, str) else json.dumps(outline, indent=2)
    prompt = (
        template.replace("{{outline}}", outline_str).replace(
            "{{reading_level}}", reading_level
        )
    )
    return _execute_json_prompt(prompt, SIMPLIFY_JSON_SCHEMA, config, llm_caller=llm_caller)
