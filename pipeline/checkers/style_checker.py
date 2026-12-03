"""Gate 3 — Style & Voice Checker (HK Traditional Chinese, Ah Ju / 施傅 / RainIsHere balance, anti-clickbait)."""

from __future__ import annotations

import json
import re
from typing import Any

from pipeline import settings
from pipeline.checkers.schemas import CheckerResult

CLICKBAIT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "Clickbait sensationalist phrasing",
        re.compile(r"(震驚|大事不妙|血洗全球|全面崩盤倒數|史詩級暴跌|不看後悔|馬上抄底)", re.IGNORECASE),
    ),
    (
        "Excessive exclamation marks or hype emojis",
        re.compile(r"([!！]{3,}|[🚀🔥😱]{3,})"),
    ),
]


def _strip_frontmatter_and_disclaimer(text: str) -> str:
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, count=1, flags=re.DOTALL)
    disclaimer = settings.load_disclaimer()
    return body.replace(disclaimer, "").strip()


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(0)
    return json.loads(cleaned)


class StyleChecker:
    """Checks Jacky Chan IP voice balance, HK Traditional Chinese quality, and anti-clickbait rules."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        client: Any | None = None,
        enable_llm: bool = True,
        min_score: float = 7.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model or settings.STYLE_MODEL
        self._client = client
        self.enable_llm = enable_llm
        self.min_score = min_score

    @property
    def client(self) -> Any:
        if self._client is None:
            if not self.api_key:
                raise RuntimeError("GEMINI_API_KEY is required for LLM style check.")
            from google import genai

            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def check_deterministic(self, text: str, content_type: str) -> tuple[list[str], list[str], dict[str, Any]]:
        errors: list[str] = []
        warnings: list[str] = []

        for label, pattern in CLICKBAIT_PATTERNS:
            hits = pattern.findall(text)
            if hits:
                errors.append(f"[CLICKBAIT] {label}: {', '.join(str(h) for h in hits)}")

        body = _strip_frontmatter_and_disclaimer(text)
        cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", body))
        details: dict[str, Any] = {"cjk_char_count": cjk_chars, "content_type": content_type}

        if content_type == "article" and (cjk_chars < 420 or cjk_chars > 950):
            warnings.append(
                f"Article CJK character count ({cjk_chars}) is outside the ideal 500–800 word target window."
            )
        elif content_type == "fb_post" and "http" not in text:
            errors.append("[FB_LINK_MISSING] Daily FB post must include the website link.")

        return errors, warnings, details

    def check_with_llm(self, text: str, content_type: str) -> tuple[bool, float, list[str], str]:
        system_prompt = settings.load_prompt("checker_style.md")
        user_msg = f"內容類型：{content_type}\n\n請審核以下草稿：\n\n{text}"
        try:
            from google.genai import types

            gen_config: Any = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.1,
            )
        except ImportError:
            gen_config = {"system_instruction": system_prompt, "temperature": 0.1}
        response = self.client.models.generate_content(
            model=self.model,
            contents=user_msg,
            config=gen_config,
        )
        parsed = _extract_json_object(response.text or "")
        score = float(parsed.get("score", 0.0))
        passed = bool(parsed.get("passed", False)) and score >= self.min_score
        issues = [str(i) for i in parsed.get("issues", [])]
        feedback = str(parsed.get("feedback_for_writer", "")).strip()
        return passed, score, issues, feedback

    def check(self, text: str, content_type: str = "article") -> CheckerResult:
        errors, warnings, details = self.check_deterministic(text, content_type)
        feedback_parts: list[str] = []

        if errors:
            feedback_parts.append("請移除所有標題黨誇張字眼與過度表情符號，並補齊必要結構（如 FB 貼文網站連結）。")

        if self.enable_llm and (self._client is not None or self.api_key):
            try:
                llm_passed, score, issues, llm_feedback = self.check_with_llm(text, content_type)
                details["llm_style_score"] = score
                details["llm_passed"] = llm_passed
                if not llm_passed:
                    for issue in issues or [f"Style score {score}/10 below threshold {self.min_score}."]:
                        errors.append(f"[STYLE_LLM] {issue}")
                    if llm_feedback:
                        feedback_parts.append(llm_feedback)
            except Exception as exc:
                details["llm_error"] = str(exc)
                errors.append(f"[STYLE_LLM_ERROR] Style LLM review failed: {exc}")
                feedback_parts.append("語氣審核呼叫異常，請保持冷靜買方口吻並重試。")

        status = "PASS" if not errors else "FAIL"
        return CheckerResult(
            checker_name="style",
            status=status,
            errors=errors,
            warnings=warnings,
            feedback_for_writer=" ".join(feedback_parts).strip(),
            details=details,
        )
