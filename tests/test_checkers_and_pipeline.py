"""Unit tests for Gate 2 (Compliance), Gate 3 (Style), and Orchestrator retry/rejection flows."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from pipeline import settings
from pipeline.llm_client import generate_text, resolve_provider
from pipeline.checkers.compliance_checker import ComplianceChecker, get_expected_disclaimer
from pipeline.checkers.schemas import CheckerResult
from pipeline.checkers.style_checker import StyleChecker
from pipeline.notifiers.notify import normalize_telegram_chat_id
from pipeline.orchestrator import PipelineOrchestrator

DISCLAIMER = settings.load_disclaimer()

CLEAN_BRIEF = f"""---
title: "2026-12-04 港股盤前速覽：美債孳息率回升與匯率防守"
date: "2026-12-04"
session: "pre_hk"
risk_score: 47
risk_zone: "中性震盪"
---

今日市場風險溫度計報 47/100（中性震盪）。從 20 年進出口廠家 FX Hedging 與買方多資產角度觀察，美債 10 年期孳息率報 4.38%，DXY 報 106.45，市場維持審慎觀望，重點留意流動性與現金流緩衝。

{DISCLAIMER}
"""

CLEAN_FB_POST = f"""🟡 【市場風險溫度計】今日 47/100（中性震盪（訊號分化區間））

1️⃣ 美國 10 年期國債孳息率報 4.38%，反映資金成本仍處高位。
2️⃣ 美元指數 (DXY) 報 106.45，離岸人民幣 (USD/CNH) 報 7.2685，跨境企業正留意 FX Hedging 節奏。
3️⃣ 黃金報 2,668.40，避險配置需求平穩。

👉 完整報告拆解、跨資產數據對照表及即時風險溫度計，請點擊本專頁頂部行動按鈕（瀏覽網站）進入「JC 財策室」查閱全文。

#JC財策室 #JCInvestTalks #買方風控 #市場風險指標 #宏觀週期 #跨資產配置

{DISCLAIMER}
"""


class FakeWriter:
    """Mock WriterAgent returning scripted drafts and recording revision feedback."""

    def __init__(self, drafts: list[str]) -> None:
        self.drafts = drafts
        self.calls: list[dict[str, Any]] = []

    def generate(self, **kwargs: Any) -> str:
        idx = min(len(self.calls), len(self.drafts) - 1)
        self.calls.append(kwargs)
        return self.drafts[idx]


class FakeGeminiResponse:
    def __init__(self, text: str) -> None:
        self.text = text


class FakeGeminiModels:
    def __init__(self, text: str) -> None:
        self._text = text

    def generate_content(self, **kwargs: Any) -> FakeGeminiResponse:
        return FakeGeminiResponse(self._text)


class FakeGeminiClient:
    def __init__(self, text: str) -> None:
        self.models = FakeGeminiModels(text)


# ---------------------------------------------------------------------------
# Gate 2: Compliance Checker Tests
# ---------------------------------------------------------------------------


def test_compliance_passes_clean_educational_content() -> None:
    checker = ComplianceChecker(enable_llm=False)
    result = checker.check(CLEAN_BRIEF)
    assert result.passed
    assert result.status == "PASS"
    assert result.errors == []
    assert result.details["disclaimer_exact_match"] is True


@pytest.mark.parametrize(
    "forbidden_snippet",
    [
        "歡迎查詢雲鋒金融開戶服務。",
        "本公司萬通保險提供最新理財方案。",
        "聯絡 YF Life 客戶經理了解更多。",
        "Yunfeng 專屬研究報告。",
        "該股目標價 120 港元，建議買入。",
        "現價買入價 50 元，止蝕位 45 元。",
        "這個策略必賺，保證回報每年 8%。",
        "私訊領取開戶優惠與儲蓄險方案。",
    ],
)
def test_compliance_blocks_forbidden_terms(forbidden_snippet: str) -> None:
    checker = ComplianceChecker(enable_llm=False)
    bad_text = f"{CLEAN_BRIEF}\n{forbidden_snippet}\n{DISCLAIMER}"
    result = checker.check(bad_text)
    assert not result.passed
    assert result.status == "FAIL"
    assert any("[HARD_BLOCK]" in e for e in result.errors)


def test_compliance_fails_when_disclaimer_missing_or_modified() -> None:
    checker = ComplianceChecker(enable_llm=False)
    no_disclaimer = CLEAN_BRIEF.replace(DISCLAIMER, "")
    res_missing = checker.check(no_disclaimer)
    assert not res_missing.passed
    assert any("[DISCLAIMER_MISSING]" in e for e in res_missing.errors)

    altered_disclaimer = CLEAN_BRIEF.replace("獨立持牌專業顧問", "專業人士")
    res_altered = checker.check(altered_disclaimer)
    assert not res_altered.passed
    assert any("[DISCLAIMER_MISSING]" in e for e in res_altered.errors)


def test_compliance_llm_audit_blocks_subtle_violation() -> None:
    fake_client = FakeGeminiClient(
        '{"passed": false, "violations": ["暗示讀者於低位買入特定科技股"], "feedback_for_writer": "移除任何暗示個股買入的表述。"}'
    )
    checker = ComplianceChecker(client=fake_client, enable_llm=True)
    result = checker.check(CLEAN_BRIEF)
    assert not result.passed
    assert any("[LLM_AUDIT]" in e for e in result.errors)
    assert "移除任何暗示個股買入" in result.feedback_for_writer


# ---------------------------------------------------------------------------
# Gate 3: Style Checker Deterministic Tests
# ---------------------------------------------------------------------------


def test_style_blocks_clickbait_and_external_fb_link() -> None:
    checker = StyleChecker(enable_llm=False)

    clickbait = f"震驚！！！市場全面崩盤倒數 🚀🚀🚀\n{DISCLAIMER}"
    res_cb = checker.check(clickbait, content_type="article")
    assert not res_cb.passed
    assert any("[CLICKBAIT]" in e for e in res_cb.errors)

    fb_with_link = f"{CLEAN_FB_POST}\nhttps://jc-invest-talks-eight.vercel.app\n{DISCLAIMER}"
    res_fb = checker.check(fb_with_link, content_type="fb_post")
    assert not res_fb.passed
    assert any("[FB_EXTERNAL_LINK_FORBIDDEN]" in e for e in res_fb.errors)

    fb_with_buyside_note = f"{CLEAN_FB_POST}\n【買方筆記】防守比預測重要。\n{DISCLAIMER}"
    res_note = checker.check(fb_with_buyside_note, content_type="fb_post")
    assert not res_note.passed
    assert any("[FB_BUY_SIDE_NOTE_REMOVED]" in e for e in res_note.errors)

    res_clean_fb = checker.check(CLEAN_FB_POST, content_type="fb_post")
    assert res_clean_fb.passed


# ---------------------------------------------------------------------------
# Orchestrator Retry & Rejection Loop Tests
# ---------------------------------------------------------------------------


def test_orchestrator_retries_and_passes_on_second_attempt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "DRAFTS_PENDING_DIR", tmp_path / "pending")
    monkeypatch.setattr(settings, "DRAFTS_REJECTED_DIR", tmp_path / "rejected")
    monkeypatch.setattr(settings, "REPO_ROOT", tmp_path)

    bad_first_draft = f"這隻股票目標價 200 元，必賺！\n{DISCLAIMER}"
    writer = FakeWriter([bad_first_draft, CLEAN_FB_POST])

    pass_data_gate = lambda _text: CheckerResult(checker_name="data_accuracy", status="PASS")
    orchestrator = PipelineOrchestrator(
        writer=writer,  # type: ignore[arg-type]
        compliance_checker=ComplianceChecker(enable_llm=False),
        style_checker=StyleChecker(enable_llm=False),
        data_stage_a_fn=lambda: CheckerResult(checker_name="data_accuracy", status="PASS"),
        data_stage_b_fn=pass_data_gate,
        max_retries=3,
    )

    outcome = orchestrator.run_single_item(
        "fb_post",
        market_snapshot={"dummy": True},
        risk_indicator={"composite_score": 47, "zone_label_zh": "中性震盪"},
        date_str="2026-12-04",
        dry_run=True,
    )

    assert outcome.passed is True
    assert outcome.attempts == 2
    assert len(writer.calls) == 2
    assert writer.calls[1]["revision_feedback"] is not None
    assert outcome.output_path.exists()
    assert "pending" in str(outcome.output_path)


def test_orchestrator_rejects_after_max_retries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "DRAFTS_PENDING_DIR", tmp_path / "pending")
    monkeypatch.setattr(settings, "DRAFTS_REJECTED_DIR", tmp_path / "rejected")
    monkeypatch.setattr(settings, "REPO_ROOT", tmp_path)

    always_bad = "歡迎開戶萬通保險，目標價 100 元，必賺！"
    writer = FakeWriter([always_bad, always_bad, always_bad])

    pass_data_gate = lambda _text: CheckerResult(checker_name="data_accuracy", status="PASS")
    orchestrator = PipelineOrchestrator(
        writer=writer,  # type: ignore[arg-type]
        compliance_checker=ComplianceChecker(enable_llm=False),
        style_checker=StyleChecker(enable_llm=False),
        data_stage_a_fn=lambda: CheckerResult(checker_name="data_accuracy", status="PASS"),
        data_stage_b_fn=pass_data_gate,
        max_retries=3,
    )

    outcome = orchestrator.run_single_item(
        "article",
        market_snapshot={"dummy": True},
        risk_indicator={"composite_score": 47, "zone_label_zh": "中性震盪"},
        date_str="2026-12-04",
        dry_run=True,
    )

    assert outcome.passed is False
    assert outcome.attempts == 3
    assert outcome.output_path.exists()
    assert "rejected" in str(outcome.output_path)
    assert "REJECTED_AUDIT_LOG" in outcome.output_path.read_text(encoding="utf-8")
    # Ensure nothing leaked into pending/
    pending_articles = tmp_path / "pending" / "articles"
    assert not pending_articles.exists() or not list(pending_articles.glob("*.md"))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("t.me/JCinvestTalks", "@JCinvestTalks"),
        ("https://t.me/JCinvestTalks", "@JCinvestTalks"),
        ("http://t.me/JCinvestTalks/", "@JCinvestTalks"),
        ("@JCinvestTalks", "@JCinvestTalks"),
        ("-1001234567890", "-1001234567890"),
    ],
)
def test_normalize_telegram_chat_id(raw: str, expected: str) -> None:
    assert normalize_telegram_chat_id(raw) == expected


def test_trilingual_article_translation_and_compliance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "DRAFTS_PENDING_DIR", tmp_path / "pending")
    monkeypatch.setattr(settings, "DRAFTS_REJECTED_DIR", tmp_path / "rejected")
    monkeypatch.setattr(settings, "REPO_ROOT", tmp_path)

    zh_cn_disclaimer = get_expected_disclaimer("zh-cn")
    en_disclaimer = get_expected_disclaimer("en")

    class FakeTrilingualWriter(FakeWriter):
        def translate_article(
            self,
            zh_hk_content: str,
            target_lang: str,
            snapshot: dict[str, Any],
            risk: dict[str, Any],
            **kwargs: Any,
        ) -> str:
            if target_lang == "zh-cn":
                return f"---\ntitle: \"宏观深度笔记\"\n---\n\n简体中文深度内容 47/100。\n\n{zh_cn_disclaimer}"
            return f"---\ntitle: \"Macro Deep Dive\"\n---\n\nEnglish institutional commentary 47/100.\n\n{en_disclaimer}"

    writer = FakeTrilingualWriter([CLEAN_BRIEF])
    pass_data = lambda _text: CheckerResult(checker_name="data_accuracy", status="PASS")
    orchestrator = PipelineOrchestrator(
        writer=writer,  # type: ignore[arg-type]
        compliance_checker=ComplianceChecker(enable_llm=False),
        style_checker=StyleChecker(enable_llm=False),
        data_stage_a_fn=lambda: CheckerResult(checker_name="data_accuracy", status="PASS"),
        data_stage_b_fn=pass_data,
        max_retries=3,
    )

    zh_hk = orchestrator.run_single_item(
        "article",
        market_snapshot={"dummy": True},
        risk_indicator={"composite_score": 47, "zone_label_zh": "中性震盪"},
        date_str="2026-12-04",
        dry_run=True,
    )
    assert zh_hk.passed
    translations = orchestrator.translate_article_locales(
        zh_hk,
        market_snapshot={"dummy": True},
        risk_indicator={"composite_score": 47, "zone_label_zh": "中性震盪"},
        dry_run=True,
    )
    assert len(translations) == 2
    assert all(t.passed for t in translations)
    assert (tmp_path / "pending" / "articles" / "zh-cn" / "2026-12-04-weekly-macro.md").exists()
    assert (tmp_path / "pending" / "articles" / "en" / "2026-12-04-weekly-macro.md").exists()

    # Simplified Chinese forbidden brand check
    checker = ComplianceChecker(enable_llm=False)
    bad_cn = f"推荐云锋金融产品。\n{zh_cn_disclaimer}"
    assert not checker.check(bad_cn, lang="zh-cn").passed


def test_unified_llm_client_github_models_and_missing_token(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    class FakeMessage:
        def __init__(self, content: str) -> None:
            self.content = content

    class FakeChoice:
        def __init__(self, content: str) -> None:
            self.message = FakeMessage(content)

    class FakeResponse:
        def __init__(self, content: str) -> None:
            self.choices = [FakeChoice(content)]

    class FakeCompletions:
        def create(self, **kwargs: Any) -> FakeResponse:
            captured.update(kwargs)
            return FakeResponse('{"passed": true, "violations": [], "feedback_for_writer": ""}')

    class FakeChat:
        def __init__(self) -> None:
            self.completions = FakeCompletions()

    class FakeOpenAIClient:
        def __init__(self) -> None:
            self.chat = FakeChat()

    out = generate_text(
        "system prompt",
        "user prompt",
        temperature=0.0,
        json_mode=True,
        model_override="openai/gpt-4o-mini",
        client=FakeOpenAIClient(),
    )
    assert '"passed": true' in out
    assert captured["model"] == "openai/gpt-4o-mini"
    assert captured["response_format"] == {"type": "json_object"}

    # Missing GITHUB_TOKEN raises a clear error under github_models provider
    monkeypatch.setattr(settings, "GITHUB_TOKEN", "")
    with pytest.raises(RuntimeError, match="GITHUB_TOKEN"):
        generate_text("sys", "usr", provider="github_models")


def test_resolve_provider_priority_and_vertex_express(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")

    # 1. AQ. Vertex AI Express Mode key takes priority over GITHUB_TOKEN
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "AQ.example-vertex-express-key")
    monkeypatch.setattr(settings, "GITHUB_TOKEN", "ghs_example_actions_token")
    assert resolve_provider() == "vertex_express"

    # 2. Standard AIza Gemini key selects gemini when OPENAI_API_KEY is absent
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "AIzaSyExampleKey123")
    assert resolve_provider() == "gemini"

    # 3. No Gemini/OpenAI/Groq key falls back to github_models when GITHUB_TOKEN is present
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    assert resolve_provider() == "github_models"

    # 4. OPENAI_API_KEY (non-gsk_) selects openai_compat
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-example")
    assert resolve_provider() == "openai_compat"

    # 5. gsk_ in OPENAI_API_KEY or GROQ_API_KEY auto-resolves to groq
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "gsk_test123")
    assert resolve_provider() == "groq"
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test456")
    assert resolve_provider() == "groq"

    # 6. Explicit LLM_PROVIDER override wins over auto
    monkeypatch.setattr(settings, "LLM_PROVIDER", "vertex_express")
    assert resolve_provider() == "vertex_express"

    # 7. Auto with no valid credentials raises a clear error
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "GITHUB_TOKEN", "")
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        resolve_provider()


def test_groq_auto_resolution_and_http_call(monkeypatch: pytest.MonkeyPatch) -> None:
    import pipeline.llm_client as llm_client_mod

    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "gsk_test123")
    monkeypatch.setattr(settings, "GROQ_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile")
    monkeypatch.setattr(settings, "GROQ_FALLBACKS", ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"])

    captured: dict[str, Any] = {}

    class FakeHttpResponse:
        status_code = 200
        text = '{"choices":[{"message":{"content":"groq ok"}}]}'

        def json(self) -> dict[str, Any]:
            return {"choices": [{"message": {"content": "groq ok"}}]}

    def fake_post(url: str, *, headers: dict[str, str], json: dict[str, Any], timeout: float) -> FakeHttpResponse:
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["timeout"] = timeout
        return FakeHttpResponse()

    monkeypatch.setattr(llm_client_mod.requests, "post", fake_post)

    out = generate_text("sys", "usr", json_mode=True)
    assert out == "groq ok"
    assert captured["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer gsk_test123"
    assert captured["json"]["model"] == "llama-3.3-70b-versatile"
    assert captured["json"]["max_tokens"] == 2500
    assert captured["json"]["response_format"] == {"type": "json_object"}
    assert captured["timeout"] == 60.0


def test_vertex_express_calls_genai_client_with_vertexai_true(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys
    import types as py_types

    captured_init: dict[str, Any] = {}
    captured_models: list[str] = []

    class FakeResponse:
        def __init__(self, text: str) -> None:
            self.text = text

    class FakeModels:
        def generate_content(self, *, model: str, contents: str, config: Any) -> FakeResponse:
            captured_models.append(model)
            return FakeResponse("vertex express ok")

    class FakeClient:
        def __init__(self, *, vertexai: bool = False, api_key: str = "") -> None:
            captured_init["vertexai"] = vertexai
            captured_init["api_key"] = api_key
            self.models = FakeModels()

    fake_genai = py_types.ModuleType("google.genai")
    fake_genai.Client = FakeClient  # type: ignore[attr-defined]
    fake_google = py_types.ModuleType("google")
    fake_google.genai = fake_genai  # type: ignore[attr-defined]

    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "AQ.test-vertex-key")

    out = generate_text("sys prompt", "user prompt")
    assert out == "vertex express ok"
    assert captured_init == {"vertexai": True, "api_key": "AQ.test-vertex-key"}
    assert captured_models == [settings.WRITER_MODEL]


def test_github_models_fallback_chain_on_empty_choices(monkeypatch: pytest.MonkeyPatch) -> None:
    import pipeline.llm_client as llm_client_mod

    monkeypatch.setattr(settings, "GITHUB_TOKEN", "ghs_test_token")
    monkeypatch.setattr(settings, "GITHUB_MODELS_MODEL", "openai/gpt-4.1-mini")
    monkeypatch.setattr(
        settings,
        "GITHUB_MODELS_FALLBACKS",
        ["openai/gpt-4.1-mini", "openai/gpt-4o", "openai/gpt-4o-mini"],
    )

    tried_models: list[str] = []
    seen_max_tokens: list[int] = []
    seen_timeouts: list[float] = []

    class FakeHttpResponse:
        def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
            self.status_code = status_code
            self._payload = payload
            self.text = str(payload)

        def json(self) -> dict[str, Any]:
            return self._payload

    def fake_post(url: str, *, headers: dict[str, str], json: dict[str, Any], timeout: float) -> FakeHttpResponse:
        assert url.endswith("/chat/completions")
        assert headers["Authorization"] == "Bearer ghs_test_token"
        assert headers["X-GitHub-Api-Version"] == "2022-11-28"
        model = json["model"]
        tried_models.append(model)
        seen_max_tokens.append(json["max_tokens"])
        seen_timeouts.append(timeout)
        if model == "openai/gpt-4.1-mini":
            return FakeHttpResponse(200, {"choices": []})  # empty choices triggers fallback
        return FakeHttpResponse(200, {"choices": [{"message": {"content": "fallback ok"}}]})

    monkeypatch.setattr(llm_client_mod.requests, "post", fake_post)

    result = generate_text(
        "sys",
        "usr",
        provider="github_models",
    )
    assert result == "fallback ok"
    assert tried_models == ["openai/gpt-4.1-mini", "openai/gpt-4o"]
    assert seen_max_tokens == [2500, 2500]
    assert seen_timeouts == [60.0, 60.0]


def test_openai_compatible_parses_raw_json_string_response() -> None:
    class FakeCompletions:
        def create(self, **kwargs: Any) -> str:
            return '{"choices":[{"message":{"content":"parsed from raw str"}}]}'

    class FakeChat:
        def __init__(self) -> None:
            self.completions = FakeCompletions()

    class FakeRawStrClient:
        def __init__(self) -> None:
            self.chat = FakeChat()

    out = generate_text("sys", "usr", client=FakeRawStrClient())
    assert out == "parsed from raw str"


def test_openrouter_auto_resolution_json_retry_and_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    import pipeline.llm_client as llm_client_mod

    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-or-v1-test")
    monkeypatch.setattr(settings, "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setattr(settings, "OPENROUTER_MODEL", "openrouter/free")
    monkeypatch.setattr(settings, "OPENROUTER_FALLBACKS", ["openrouter/free"])

    assert resolve_provider() == "openrouter"

    calls: list[dict[str, Any]] = []

    class FakeHttpResponse:
        def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
            self.status_code = status_code
            self._payload = payload
            self.text = str(payload)

        def json(self) -> dict[str, Any]:
            return self._payload

    def fake_post(url: str, *, headers: dict[str, str], json: dict[str, Any], timeout: float) -> FakeHttpResponse:
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert headers["Authorization"] == "Bearer sk-or-v1-test"
        assert headers["X-Title"] == "JC Invest Talks"
        assert json["max_tokens"] == 8000
        assert timeout == 90.0
        calls.append(dict(json))
        # Call 1: HTTP 400 rejecting reasoning/response_format -> retries immediately without them (Call 2)
        if len(calls) == 1:
            return FakeHttpResponse(400, {"error": "reasoning unsupported"})
        # Call 2: empty content with finish_reason=length -> triggers next openrouter/free attempt (Call 3)
        if len(calls) == 2:
            return FakeHttpResponse(200, {"choices": [{"finish_reason": "length", "message": {"content": ""}}]})
        # Call 3: succeeds!
        return FakeHttpResponse(200, {"choices": [{"message": {"content": '{"passed": true}'}}]})

    monkeypatch.setattr(llm_client_mod.requests, "post", fake_post)

    out = generate_text("sys", "usr", json_mode=True)
    assert out == '{"passed": true}'
    assert len(calls) == 3
    assert calls[0]["model"] == "openrouter/free"
    assert calls[0]["reasoning"] == {"effort": "low"}
    assert "response_format" in calls[0]
    assert "reasoning" not in calls[1]
    assert "response_format" not in calls[1]


def test_deepseek_top_priority_and_openrouter_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    import pipeline.llm_client as llm_client_mod

    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "sk-deepseek-test")
    monkeypatch.setattr(settings, "DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setattr(settings, "DEEPSEEK_MODEL", "deepseek-chat")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "sk-or-v1-backup")
    monkeypatch.setattr(settings, "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setattr(settings, "OPENROUTER_MODEL", "openrouter/free")
    monkeypatch.setattr(settings, "OPENROUTER_FALLBACKS", ["openrouter/free"])

    # DeepSeek wins #1 priority even when OpenRouter is also configured
    assert resolve_provider() == "deepseek"

    seen_urls: list[str] = []

    class FakeHttpResponse:
        def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
            self.status_code = status_code
            self._payload = payload
            self.text = str(payload)

        def json(self) -> dict[str, Any]:
            return self._payload

    def fake_post_ok(url: str, *, headers: dict[str, str], json: dict[str, Any], timeout: float) -> FakeHttpResponse:
        seen_urls.append(url)
        assert url == "https://api.deepseek.com/chat/completions"
        assert headers["Authorization"] == "Bearer sk-deepseek-test"
        assert json["model"] == "deepseek-chat"
        assert json["max_tokens"] == 4000
        assert json["response_format"] == {"type": "json_object"}
        assert timeout == 90.0
        return FakeHttpResponse(200, {"choices": [{"message": {"content": '{"passed": true}'}}]})

    monkeypatch.setattr(llm_client_mod.requests, "post", fake_post_ok)
    assert generate_text("sys", "usr", json_mode=True) == '{"passed": true}'

    # If DeepSeek returns HTTP 402 (insufficient balance), automatically falls back to OpenRouter
    fallback_urls: list[str] = []

    def fake_post_fallback(url: str, *, headers: dict[str, str], json: dict[str, Any], timeout: float) -> FakeHttpResponse:
        fallback_urls.append(url)
        if "api.deepseek.com" in url:
            return FakeHttpResponse(402, {"error": "Insufficient Balance"})
        return FakeHttpResponse(200, {"choices": [{"message": {"content": "openrouter rescue"}}]})

    monkeypatch.setattr(llm_client_mod.requests, "post", fake_post_fallback)
    assert generate_text("sys", "usr") == "openrouter rescue"
    assert fallback_urls == [
        "https://api.deepseek.com/chat/completions",
        "https://openrouter.ai/api/v1/chat/completions",
    ]


def test_trilingual_brief_translation_and_compliance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "DRAFTS_PENDING_DIR", tmp_path / "pending")
    monkeypatch.setattr(settings, "DRAFTS_REJECTED_DIR", tmp_path / "rejected")
    monkeypatch.setattr(settings, "REPO_ROOT", tmp_path)

    zh_cn_disclaimer = get_expected_disclaimer("zh-cn")
    en_disclaimer = get_expected_disclaimer("en")

    class FakeTrilingualBriefWriter(FakeWriter):
        def translate_brief(
            self,
            zh_hk_content: str,
            target_lang: str,
            snapshot: dict[str, Any],
            risk: dict[str, Any],
            **kwargs: Any,
        ) -> str:
            if target_lang == "zh-cn":
                return f"---\ntitle: \"港股盘前速览\"\n---\n\n简体中文盘前速览 47/100。\n\n{zh_cn_disclaimer}"
            return f"---\ntitle: \"HK Pre-Market Brief\"\n---\n\nEnglish institutional pre-market brief 47/100.\n\n{en_disclaimer}"

    writer = FakeTrilingualBriefWriter([CLEAN_BRIEF])
    pass_data = lambda _text: CheckerResult(checker_name="data_accuracy", status="PASS")
    orchestrator = PipelineOrchestrator(
        writer=writer,  # type: ignore[arg-type]
        compliance_checker=ComplianceChecker(enable_llm=False),
        style_checker=StyleChecker(enable_llm=False),
        data_stage_a_fn=lambda: CheckerResult(checker_name="data_accuracy", status="PASS"),
        data_stage_b_fn=pass_data,
        max_retries=3,
    )

    zh_hk = orchestrator.run_single_item(
        "premarket_brief",
        market_snapshot={"dummy": True},
        risk_indicator={"composite_score": 47, "zone_label_zh": "中性震盪"},
        session="pre_hk",
        date_str="2026-12-06",
        dry_run=True,
    )
    assert zh_hk.passed
    translations = orchestrator.translate_brief_locales(
        zh_hk,
        market_snapshot={"dummy": True},
        risk_indicator={"composite_score": 47, "zone_label_zh": "中性震盪"},
        dry_run=True,
    )
    assert len(translations) == 2
    assert all(t.passed for t in translations)
    assert (tmp_path / "pending" / "briefs" / "zh-cn" / "2026-12-06-hk.md").exists()
    assert (tmp_path / "pending" / "briefs" / "en" / "2026-12-06-hk.md").exists()


@pytest.mark.parametrize(
    ("ng_text", "lang"),
    [
        (f"市場恐慌情緒升溫，建議投資者立即減倉。\n\n{DISCLAIMER}", "zh-hk"),
        (f"買方宜控制倉位槓桿並減持風險資產。\n\n{DISCLAIMER}", "zh-hk"),
        (f"低風險進攻階段適合逐步加碼風險資產。\n\n{DISCLAIMER}", "zh-hk"),
        (f"市场震荡，建议减仓观望。\n\n{get_expected_disclaimer('zh-cn')}", "zh-cn"),
        (f"Investors should accumulate equities and overweight tech.\n\n{get_expected_disclaimer('en')}", "en"),
    ],
)
def test_compliance_sfc_finfluencer_blocks_ng_advisory_wording(ng_text: str, lang: str) -> None:
    checker = ComplianceChecker(enable_llm=False)
    result = checker.check(ng_text, lang=lang)
    assert not result.passed
    assert result.status == "FAIL"
    assert any("[HARD_BLOCK]" in e for e in result.errors)


def test_compliance_sfc_finfluencer_passes_ok_observational_wording() -> None:
    checker = ComplianceChecker(enable_llm=False)

    ok_zh_hk = (
        "買方研究視角：跨資產訊號分化與區間震盪期間，機構買方一般較著重檢視倉位槓桿水平及匯率、利率對沖紀律；"
        f"本內容不構成任何投資建議。\n\n{DISCLAIMER}"
    )
    res_hk = checker.check(ok_zh_hk, lang="zh-hk")
    assert res_hk.passed, res_hk.errors

    ok_en = (
        "Buy-Side Research Perspective: During periods of cross-asset divergence, institutional buy-side frameworks "
        "typically focus on leverage discipline, liquidity buffers, and FX/rate hedging.\n\n"
        f"{get_expected_disclaimer('en')}"
    )
    res_en = checker.check(ok_en, lang="en")
    assert res_en.passed, res_en.errors


def test_telegram_auto_discovers_numeric_chat_id_on_400(monkeypatch: pytest.MonkeyPatch) -> None:
    import pipeline.notifiers.notify as notify_mod

    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "123456:TEST_TOKEN")
    monkeypatch.setattr(settings, "TELEGRAM_CHAT_ID", "@JCinvestTalks")

    posted_chat_ids: list[str] = []

    class FakeResp:
        def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
            self.status_code = status_code
            self._payload = payload
            self.text = str(payload)

        def json(self) -> dict[str, Any]:
            return self._payload

    def fake_post(url: str, *, json: dict[str, Any], timeout: float) -> FakeResp:
        assert url.endswith("/sendMessage")
        posted_chat_ids.append(str(json["chat_id"]))
        if json["chat_id"] == "@JCinvestTalks":
            return FakeResp(400, {"ok": False, "description": "Bad Request: chat not found"})
        return FakeResp(200, {"ok": True, "result": {"message_id": 99}})

    def fake_get(url: str, *, timeout: float) -> FakeResp:
        assert url.endswith("/getUpdates")
        return FakeResp(
            200,
            {
                "ok": True,
                "result": [
                    {"update_id": 1, "message": {"chat": {"id": 111111}}},
                    {"update_id": 2, "channel_post": {"chat": {"id": -100987654321}}},
                ],
            },
        )

    monkeypatch.setattr(notify_mod.requests, "post", fake_post)
    monkeypatch.setattr(notify_mod.requests, "get", fake_get)

    assert notify_mod.send_telegram_message("Hello JC Invest Talks") is True
    assert posted_chat_ids == ["@JCinvestTalks", "-100987654321"]


def test_notify_draft_ready_sends_two_clean_telegram_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    import pipeline.notifiers.notify as notify_mod

    sent_messages: list[str] = []

    def fake_send(text: str, *, dry_run: bool = False) -> bool:
        sent_messages.append(text)
        return True

    monkeypatch.setattr(notify_mod, "send_telegram_message", fake_send)

    ok = notify_mod.notify_draft_ready(
        title="[Draft Queue] 2026-12-06 sunday_recap (Risk 59/100)",
        risk_score=59,
        risk_zone_zh="中性震盪（訊號分化區間）",
        pr_url="https://github.com/JCinvestTalks/JC_Invest_Talks/pull/12",
        fb_post_text=CLEAN_FB_POST,
        file_list=["drafts/pending/articles/2026-12-06-sunday-recap.md", "drafts/pending/fb/2026-12-06-sunday_recap-fb.md"],
    )
    assert ok is True
    assert len(sent_messages) == 2
    assert "pull/12" in sent_messages[0]
    assert "drafts/pending/fb/2026-12-06-sunday_recap-fb.md" in sent_messages[0]
    # Message 2 must be PURE FB post text with zero wrapper lines
    assert sent_messages[1] == CLEAN_FB_POST.strip()


def test_companion_fb_post_filename_unique_per_mode() -> None:
    from pipeline.orchestrator import _build_filename

    assert _build_filename("fb_post", "2026-12-06", "pre_hk", mode="premarket_hk") == "2026-12-06-premarket_hk-fb.md"
    assert _build_filename("fb_post", "2026-12-06", "pre_us", mode="premarket_us") == "2026-12-06-premarket_us-fb.md"
    assert _build_filename("fb_post", "2026-12-06", "weekly", mode="sunday_recap") == "2026-12-06-sunday_recap-fb.md"
    assert _build_filename("fb_post", "2026-12-06", "pre_hk", mode="daily_focus_stocks") == "2026-12-06-daily_focus_stocks-fb.md"
