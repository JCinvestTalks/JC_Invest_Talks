"""Strictly JSON-grounded Writer Agent powered by Google Gemini API."""

from __future__ import annotations

import json
from typing import Any, Literal

from pipeline import settings

ContentType = Literal["premarket_brief", "fb_post", "article"]

PROMPT_MAP: dict[ContentType, str] = {
    "premarket_brief": "writer_brief.md",
    "fb_post": "writer_fb.md",
    "article": "writer_article.md",
}


class WriterAgent:
    """Generates HK Traditional Chinese buy-side content strictly from validated JSON."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        client: Any | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model or settings.WRITER_MODEL
        self._client = client

    @property
    def client(self) -> Any:
        if self._client is None:
            if not self.api_key:
                raise RuntimeError("GEMINI_API_KEY is not configured.")
            from google import genai

            self._client = genai.Client(api_key=self.api_key)
        return self._client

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
        if topic_hint:
            payload["topic_hint"] = topic_hint

        parts = [
            "以下是經系統校驗的唯一合法數據來源 (JSON)。嚴禁引用任何此 JSON 以外的市場價格、漲跌幅或分數：",
            "```json",
            json.dumps(payload, ensure_ascii=False, indent=2),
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
        topic_hint: str | None = None,
        revision_feedback: list[str] | None = None,
        previous_draft: str | None = None,
    ) -> str:
        """Invoke Gemini API to generate or revise a strictly JSON-grounded draft."""
        system_instruction = self.build_system_instruction(content_type)
        user_prompt = self.build_user_prompt(
            content_type,
            market_snapshot,
            risk_indicator,
            session=session,
            risk_history=risk_history,
            topic_hint=topic_hint,
            revision_feedback=revision_feedback,
            previous_draft=previous_draft,
        )
        try:
            from google.genai import types

            gen_config: Any = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.35,
            )
        except ImportError:
            gen_config = {"system_instruction": system_instruction, "temperature": 0.35}

        response = self.client.models.generate_content(
            model=self.model,
            contents=user_prompt,
            config=gen_config,
        )
        text = (response.text or "").strip()
        if not text:
            raise RuntimeError(f"WriterAgent returned empty text for {content_type}.")
        return text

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
        if target_lang not in ("zh-cn", "en"):
            raise ValueError(f"Unsupported target_lang: {target_lang}")

        persona = settings.load_prompt("persona_jacky.md")
        translate_prompt = settings.load_prompt("writer_article_translate.md")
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
            json.dumps(ground_truth, ensure_ascii=False, indent=2),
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

        try:
            from google.genai import types

            gen_config: Any = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.2,
            )
        except ImportError:
            gen_config = {"system_instruction": system_instruction, "temperature": 0.2}

        response = self.client.models.generate_content(
            model=self.model,
            contents="\n".join(parts),
            config=gen_config,
        )
        text = (response.text or "").strip()
        if not text:
            raise RuntimeError(f"WriterAgent returned empty translation for target_lang={target_lang}.")
        return text
