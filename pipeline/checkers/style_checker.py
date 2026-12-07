"""Gate 3 — Style & Voice Checker (HK Traditional Chinese, Ah Ju / 施傅 / RainIsHere balance, anti-clickbait)."""

from __future__ import annotations

import json
import re
from typing import Any

from pipeline import settings
from pipeline.llm_client import generate_text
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
        provider: str | None = None,
        enable_llm: bool = True,
        min_score: float = 7.0,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self._client = client
        self.provider = provider
        self.enable_llm = enable_llm
        self.min_score = min_score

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
        elif content_type in ("daily_focus_stocks", "global_news_brief") and cjk_chars < 500:
            warnings.append(
                f"{content_type} CJK character count ({cjk_chars}) looks short for a 20-item structured briefing."
            )
        elif content_type == "sunday_recap" and cjk_chars < 700:
            warnings.append(
                f"Sunday recap CJK character count ({cjk_chars}) looks short for a 4-section weekly report."
            )
        elif content_type == "fb_post":
            if re.search(r"(?:https?://|www\.|[a-z0-9-]+\.(?:vercel\.app|com|hk|org|net|io)\b)", body, re.IGNORECASE):
                errors.append(
                    "[FB_EXTERNAL_LINK_FORBIDDEN] External URLs/links are forbidden in Facebook posts "
                    "(to prevent Facebook reach throttling); invite readers to tap the Page Action Button instead."
                )
            if "【買方筆記】" in body:
                errors.append(
                    "[FB_BUY_SIDE_NOTE_REMOVED] Remove the '【買方筆記】' section; keep the FB post focused on draft highlights and the Page Action Button CTA."
                )

        return errors, warnings, details

    def check_with_llm(self, text: str, content_type: str) -> tuple[bool, float, list[str], str]:
        system_prompt = settings.load_prompt("checker_style.md")
        user_msg = f"內容類型：{content_type}\n\n請審核以下草稿：\n\n{text}"
        raw_text = generate_text(
            system_prompt,
            user_msg,
            temperature=0.1,
            json_mode=True,
            model_override=self.model,
            provider=self.provider,
            client=self._client,
            api_key=self.api_key,
        )
        parsed = _extract_json_object(raw_text)
        score = float(parsed.get("score", 0.0))
        passed = bool(parsed.get("passed", False)) and score >= self.min_score
        issues = [str(i) for i in parsed.get("issues", [])]
        feedback = str(parsed.get("feedback_for_writer", "")).strip()
        return passed, score, issues, feedback

    def check(self, text: str, content_type: str = "article") -> CheckerResult:
        errors, warnings, details = self.check_deterministic(text, content_type)
        feedback_parts: list[str] = []

        if errors:
            feedback_parts.append(
                "請移除所有標題黨誇張字眼與過度表情符號；若為 FB 貼文，嚴禁包含任何 http/https 外部網址連結及【買方筆記】段落，請改為引導讀者點擊專頁頂部行動按鈕（瀏覽網站）閱讀全文。"
            )

        has_creds = self._client is not None or bool(self.api_key) or settings.has_llm_credentials(self.provider)
        if self.enable_llm and has_creds:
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
