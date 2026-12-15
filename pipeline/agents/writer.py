"""Strictly JSON-grounded Writer Agent using the unified LLM client (default: GitHub Models)."""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pipeline import settings
from pipeline.checkers.compliance_checker import get_expected_disclaimer
from pipeline.llm_client import generate_text

ContentType = Literal[
    "premarket_brief",
    "fb_post",
    "article",
    "daily_focus_stocks",
    "global_news_brief",
    "sunday_recap",
]

PROMPT_MAP: dict[ContentType, str] = {
    "premarket_brief": "writer_brief.md",
    "fb_post": "writer_fb.md",
    "article": "writer_article.md",
    "daily_focus_stocks": "writer_focus_stocks.md",
    "global_news_brief": "writer_global_news.md",
    "sunday_recap": "writer_sunday_recap.md",
}


def _clean_and_ensure_disclaimer(raw: str, lang: str = "zh-hk") -> str:
    """Strip accidental code fences, fix missing opening YAML fence, and guarantee exact verbatim SFC disclaimer."""
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    if text.startswith("title:") and "\n---" in text:
        text = f"---\n{text}"

    disclaimer = get_expected_disclaimer(lang)
    if disclaimer not in text:
        # Remove any partially truncated or slightly altered trailing disclaimer line
        text = re.sub(
            r"\n+(?:---\s*\n+)?(?:免[責责][聲声]明|Disclaimer)\s*[：:].*$",
            "",
            text,
            flags=re.DOTALL,
        ).rstrip()
        text = f"{text}\n\n{disclaimer}"
    return text


class WriterAgent:
    """Generates HK Traditional Chinese buy-side content strictly from validated JSON."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        client: Any | None = None,
        provider: str | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self._client = client
        self.provider = provider

    def build_system_instruction(self, content_type: ContentType) -> str:
        persona = settings.load_prompt("persona_jacky.md")
        task_prompt = settings.load_prompt(PROMPT_MAP[content_type])
        disclaimer = settings.load_disclaimer()
        return (
            f"{persona}\n\n---\n\n{task_prompt}\n\n---\n\n"
            f"## 強制免責聲明（必須一字不差置於文末）\n{disclaimer}\n"
        )

    def build_user_prompt(
        self,
        content_type: ContentType,
        market_snapshot: dict[str, Any],
        risk_indicator: dict[str, Any],
        *,
        session: str = "pre_hk",
        risk_history: list[dict[str, Any]] | None = None,
        focus_stocks: dict[str, Any] | None = None,
        daily_news: dict[str, Any] | None = None,
        topic_hint: str | None = None,
        revision_feedback: list[str] | None = None,
        previous_draft: str | None = None,
    ) -> str:
        payload: dict[str, Any] = {
            "content_type": content_type,
            "session": session,
            "site_url": settings.SITE_URL,
            "risk_indicator": risk_indicator,
            "market_snapshot": market_snapshot,
        }
        if risk_history:
            payload["risk_history_last_7d"] = risk_history[-7:]
        if focus_stocks:
            payload["focus_stocks"] = focus_stocks
        if daily_news:
            payload["daily_news"] = daily_news
        if topic_hint:
            payload["topic_hint"] = topic_hint

        parts = [
            "以下是經系統校驗的唯一合法數據來源 (JSON)。嚴禁引用任何此 JSON 以外的市場價格、漲跌幅或分數：",
            "```json",
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            "```",
        ]

        if revision_feedback and previous_draft:
            parts.extend(
                [
                    "\n## 審核退回修改要求（請逐項修正以下問題，並保持所有數據與 JSON 100% 一致）",
                    "\n".join(f"- {fb}" for fb in revision_feedback),
                    "\n### 上一版草稿",
                    previous_draft,
                ]
            )
        else:
            parts.append("\n請直接輸出最終 Markdown（或貼文）內容，勿添加多餘解釋。")

        return "\n".join(parts)

    def generate(
        self,
        content_type: ContentType,
        market_snapshot: dict[str, Any],
        risk_indicator: dict[str, Any],
        *,
        session: str = "pre_hk",
        risk_history: list[dict[str, Any]] | None = None,
        focus_stocks: dict[str, Any] | None = None,
        daily_news: dict[str, Any] | None = None,
        topic_hint: str | None = None,
        revision_feedback: list[str] | None = None,
        previous_draft: str | None = None,
    ) -> str:
        """Invoke configured LLM provider to generate or revise a strictly JSON-grounded draft."""
        system_instruction = self.build_system_instruction(content_type)
        user_prompt = self.build_user_prompt(
            content_type,
            market_snapshot,
            risk_indicator,
            session=session,
            risk_history=risk_history,
            focus_stocks=focus_stocks,
            daily_news=daily_news,
            topic_hint=topic_hint,
            revision_feedback=revision_feedback,
            previous_draft=previous_draft,
        )
        raw = generate_text(
            system_instruction,
            user_prompt,
            temperature=0.35,
            json_mode=False,
            model_override=self.model,
            provider=self.provider,
            client=self._client,
            api_key=self.api_key,
        )
        return _clean_and_ensure_disclaimer(raw, lang="zh-hk")

    def _translate_markdown(
        self,
        zh_hk_content: str,
        target_lang: Literal["zh-cn", "en"],
        snapshot: dict[str, Any],
        risk: dict[str, Any],
        *,
        prompt_filename: str,
        revision_feedback: list[str] | None = None,
        previous_draft: str | None = None,
    ) -> str:
        if target_lang not in ("zh-cn", "en"):
            raise ValueError(f"Unsupported target_lang: {target_lang}")

        persona = settings.load_prompt("persona_jacky.md")
        translate_prompt = settings.load_prompt(prompt_filename)
        system_instruction = f"{persona}\n\n---\n\n{translate_prompt}"

        ground_truth = {
            "target_lang": target_lang,
            "risk_indicator": risk,
            "market_snapshot": snapshot,
        }
        parts = [
            f"目標語言 (`target_lang`): `{target_lang}`",
            "\n### 已通過三重審核的香港繁體中文原文 (`zh-hk`)",
            zh_hk_content,
            "\n### 數據來源 JSON（翻譯後所有數字必須 100% 一致）",
            "```json",
            json.dumps(ground_truth, ensure_ascii=False, separators=(",", ":")),
            "```",
        ]
        if revision_feedback and previous_draft:
            parts.extend(
                [
                    "\n### 審核退回修改要求（請逐項修正，並保留完整 Frontmatter、精確數字與對應語言免責聲明）",
                    "\n".join(f"- {fb}" for fb in revision_feedback),
                    "\n### 上一版翻譯草稿",
                    previous_draft,
                ]
            )

        raw = generate_text(
            system_instruction,
            "\n".join(parts),
            temperature=0.2,
            json_mode=False,
            model_override=self.model,
            provider=self.provider,
            client=self._client,
            api_key=self.api_key,
        )
        return _clean_and_ensure_disclaimer(raw, lang=target_lang)

    def translate_article(
        self,
        zh_hk_content: str,
        target_lang: Literal["zh-cn", "en"],
        snapshot: dict[str, Any],
        risk: dict[str, Any],
        *,
        revision_feedback: list[str] | None = None,
        previous_draft: str | None = None,
    ) -> str:
        """Translate an approved zh-hk deep-dive article into zh-cn or en preserving all numbers and frontmatter."""
        return self._translate_markdown(
            zh_hk_content,
            target_lang,
            snapshot,
            risk,
            prompt_filename="writer_article_translate.md",
            revision_feedback=revision_feedback,
            previous_draft=previous_draft,
        )

    def translate_brief(
        self,
        zh_hk_content: str,
        target_lang: Literal["zh-cn", "en"],
        snapshot: dict[str, Any],
        risk: dict[str, Any],
        *,
        revision_feedback: list[str] | None = None,
        previous_draft: str | None = None,
    ) -> str:
        """Translate an approved zh-hk Pre-Market Brief into zh-cn or en preserving all numbers and frontmatter."""
        return self._translate_markdown(
            zh_hk_content,
            target_lang,
            snapshot,
            risk,
            prompt_filename="writer_brief_translate.md",
            revision_feedback=revision_feedback,
            previous_draft=previous_draft,
        )
