"""Main Multi-Agent Orchestrator: Collector -> Stage A -> Writer -> 3 Checkers -> Draft PR + Telegram."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Callable

from pipeline import settings
from pipeline.agents.writer import ContentType, WriterAgent
from pipeline.checkers.compliance_checker import ComplianceChecker
from pipeline.checkers.schemas import CheckerResult
from pipeline.checkers.style_checker import StyleChecker
from pipeline.notifiers.fb_card import generate_fb_card_png
from pipeline.notifiers.github_pr import open_draft_pr
from pipeline.notifiers.notify import notify_draft_ready, notify_pipeline_failure

HKT = timezone(timedelta(hours=8))


@dataclass
class GenerationOutcome:
    content_type: ContentType
    passed: bool
    attempts: int
    draft_text: str
    output_path: Path
    checker_results: list[CheckerResult]
    lang: str = "zh-hk"


def _default_data_stage_a() -> CheckerResult:
    """Invoke Stage A Data Accuracy Checker via pipeline.checkers.data_checker."""
    from pipeline.checkers import data_checker

    snapshot, risk = data_checker._load_models(
        settings.MARKET_SNAPSHOT_PATH,
        settings.RISK_INDICATOR_PATH,
    )
    return data_checker.validate_stage_a(snapshot, risk)


def _default_data_stage_b(draft_text: str) -> CheckerResult:
    """Invoke Stage B Data Accuracy Checker (numeric regex cross-check against JSON)."""
    from pipeline.checkers import data_checker

    snapshot, risk = data_checker._load_models(
        settings.MARKET_SNAPSHOT_PATH,
        settings.RISK_INDICATOR_PATH,
    )
    return data_checker.validate_stage_b(draft_text, snapshot, risk)


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _pending_subdir(content_type: ContentType) -> Path:
    mapping = {
        "premarket_brief": settings.DRAFTS_PENDING_DIR / "briefs",
        "daily_focus_stocks": settings.DRAFTS_PENDING_DIR / "briefs",
        "global_news_brief": settings.DRAFTS_PENDING_DIR / "briefs",
        "fb_post": settings.DRAFTS_PENDING_DIR / "fb",
        "article": settings.DRAFTS_PENDING_DIR / "articles",
        "sunday_recap": settings.DRAFTS_PENDING_DIR / "articles",
    }
    target = mapping[content_type]
    target.mkdir(parents=True, exist_ok=True)
    return target


def _build_filename(
    content_type: ContentType,
    date_str: str,
    session: str,
    *,
    mode: str | None = None,
) -> str:
    if content_type == "premarket_brief":
        suffix = "hk" if session == "pre_hk" else "us"
        return f"{date_str}-{suffix}.md"
    if content_type == "fb_post":
        if mode:
            return f"{date_str}-{mode}-fb.md"
        return f"{date_str}-fb.md"
    if content_type == "daily_focus_stocks":
        return f"{date_str}-focus-stocks.md"
    if content_type == "global_news_brief":
        return f"{date_str}-global-news.md"
    if content_type == "sunday_recap":
        return f"{date_str}-sunday-recap.md"
    return f"{date_str}-weekly-macro.md"


def _extract_frontmatter_title(draft_text: str, fallback: str) -> str:
    fm_match = re.match(r"^---\s*\n(.*?)\n---", draft_text, re.DOTALL)
    if fm_match:
        t_match = re.search(r'^title:\s*["\']?(.+?)["\']?\s*$', fm_match.group(1), re.MULTILINE)
        if t_match:
            return t_match.group(1).strip()
    return fallback


def _extract_fb_topic_hint(primary_outcome: GenerationOutcome, mode: str) -> str:
    """Pass the approved primary draft title, summary, and body excerpt so the FB post summarizes its exact highlights (with ZERO external URLs)."""
    title = ""
    summary = ""
    body_text = primary_outcome.draft_text
    fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n?", primary_outcome.draft_text, re.DOTALL)
    if fm_match:
        fm_block = fm_match.group(1)
        body_text = primary_outcome.draft_text[fm_match.end():]
        t_match = re.search(r'^title:\s*["\']?(.+?)["\']?\s*$', fm_block, re.MULTILINE)
        s_match = re.search(r'^summary:\s*["\']?(.+?)["\']?\s*$', fm_block, re.MULTILINE)
        if t_match:
            title = t_match.group(1).strip()
        if s_match:
            summary = s_match.group(1).strip()

    disclaimer = settings.load_disclaimer()
    clean_body = body_text.replace(disclaimer, "").strip()
    if len(clean_body) > 2400:
        clean_body = clean_body[:2400].rstrip() + "..."

    parts = [
        f"請直接根據以下剛審核通過的主草稿《{title or mode}》提煉精華重點摘要 Facebook 貼文，吸引讀者點擊 Facebook 專頁頂部的「行動按鈕（瀏覽網站）」進入網站閱讀完整全文與數據圖表。",
        "【重要規則】：1) 嚴禁在貼文內出現任何 http/https 或外部網址連結（避免 Facebook 限流）；2) 不要寫【買方筆記】段落；3) 貼文內的 3 大亮點必須忠實濃縮下方主草稿的核心內容，且所有數字與 JSON 100% 一致。",
    ]
    if summary:
        parts.append(f"主草稿摘要：{summary}")
    if clean_body:
        parts.append(f"主草稿正文節錄：\n{clean_body}")
    return "\n\n".join(parts)


def _verify_focus_stocks_draft(draft_text: str, focus_stocks: dict[str, Any] | None) -> CheckerResult:
    """Verify 20-stock coverage against data/focus_stocks.json without false-failing on news headlines."""
    stocks = (focus_stocks or {}).get("stocks") or []
    errors: list[str] = []
    if not stocks:
        errors.append("focus_stocks.json contains no stocks.")
    else:
        missing = [
            str(s.get("symbol", ""))
            for s in stocks
            if s.get("symbol") and str(s["symbol"]).upper() not in draft_text.upper()
        ]
        # Require at least 18 of 20 tickers to be explicitly present in the briefing
        if len(missing) > 2:
            errors.append(
                f"Draft is missing {len(missing)} focus stock tickers from focus_stocks.json: {', '.join(missing[:10])}"
            )
    return CheckerResult(
        checker_name="data_accuracy",
        status="PASS" if not errors else "FAIL",
        errors=errors,
        feedback_for_writer=(
            "請確保文中完整覆蓋 focus_stocks.json 內全部 20 隻焦點股的代號、收市價及漲跌幅。"
            if errors
            else ""
        ),
    )


def _verify_global_news_draft(draft_text: str) -> CheckerResult:
    """Verify non-empty structured 20-item news briefing without false-failing on external news figures."""
    bullet_lines = [
        line for line in draft_text.splitlines() if re.match(r"^\s*(?:[-*]|\d+\.)\s+\S", line)
    ]
    errors: list[str] = []
    if len(bullet_lines) < 15:
        errors.append(
            f"Global news briefing contains only {len(bullet_lines)} bullet/numbered items; expected 20 curated items."
        )
    return CheckerResult(
        checker_name="data_accuracy",
        status="PASS" if not errors else "FAIL",
        errors=errors,
        feedback_for_writer=(
            "請確保以清晰條列（Bullet Points 或編號 1–20）完整整理 20 條全球核心政經與市場動態。"
            if errors
            else ""
        ),
    )


class PipelineOrchestrator:
    """Coordinates Writer Agent + 3-Gate Checkers with retry/revision loop and Draft Queue output."""

    def __init__(
        self,
        *,
        writer: WriterAgent | None = None,
        compliance_checker: ComplianceChecker | None = None,
        style_checker: StyleChecker | None = None,
        data_stage_a_fn: Callable[[], CheckerResult] | None = None,
        data_stage_b_fn: Callable[[str], CheckerResult] | None = None,
        max_retries: int | None = None,
    ) -> None:
        self.writer = writer or WriterAgent()
        self.compliance_checker = compliance_checker or ComplianceChecker()
        self.style_checker = style_checker or StyleChecker()
        self.data_stage_a_fn = data_stage_a_fn or _default_data_stage_a
        self.data_stage_b_fn = data_stage_b_fn or _default_data_stage_b
        self.max_retries = max_retries or settings.MAX_RETRIES

    def run_single_item(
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
        date_str: str | None = None,
        mode: str | None = None,
        dry_run: bool = False,
    ) -> GenerationOutcome:
        """Generate one piece of content and enforce ALL 3 Checker gates with up to MAX_RETRIES."""
        today_hkt = date_str or datetime.now(HKT).strftime("%Y-%m-%d")
        revision_feedback: list[str] = []
        previous_draft: str | None = None
        last_results: list[CheckerResult] = []
        draft_text = ""

        for attempt in range(1, self.max_retries + 1):
            gen_kwargs: dict[str, Any] = {
                "content_type": content_type,
                "market_snapshot": market_snapshot,
                "risk_indicator": risk_indicator,
                "session": session,
                "risk_history": risk_history,
                "topic_hint": topic_hint,
                "revision_feedback": revision_feedback or None,
                "previous_draft": previous_draft,
            }
            if focus_stocks is not None:
                gen_kwargs["focus_stocks"] = focus_stocks
            if daily_news is not None:
                gen_kwargs["daily_news"] = daily_news
            draft_text = self.writer.generate(**gen_kwargs)

            if content_type == "daily_focus_stocks":
                gate1 = _verify_focus_stocks_draft(draft_text, focus_stocks)
            elif content_type == "global_news_brief":
                gate1 = _verify_global_news_draft(draft_text)
            else:
                gate1 = self.data_stage_b_fn(draft_text)
            gate2 = self.compliance_checker.check(draft_text)
            gate3 = self.style_checker.check(draft_text, content_type=content_type)
            last_results = [gate1, gate2, gate3]

            gate_summary = ", ".join(f"{r.checker_name}={r.status}" for r in last_results)
            print(
                f"[ATTEMPT {attempt}/{self.max_retries}] {content_type} (zh-hk): {gate_summary}",
                flush=True,
            )
            for r in last_results:
                if not r.passed:
                    for err in r.errors:
                        print(f"  - [{r.checker_name}] {err}", flush=True)

            if all(r.passed for r in last_results):
                out_path = _pending_subdir(content_type) / _build_filename(
                    content_type, today_hkt, session, mode=mode
                )
                out_path.write_text(draft_text + "\n", encoding="utf-8")
                return GenerationOutcome(
                    content_type=content_type,
                    passed=True,
                    attempts=attempt,
                    draft_text=draft_text,
                    output_path=out_path,
                    checker_results=last_results,
                )

            previous_draft = draft_text
            revision_feedback = []
            for r in last_results:
                if not r.passed:
                    if r.feedback_for_writer:
                        revision_feedback.append(f"[{r.checker_name}] {r.feedback_for_writer}")
                    for err in r.errors:
                        revision_feedback.append(f"[{r.checker_name}] {err}")

        # Exhausted MAX_RETRIES -> save to drafts/rejected/ and alert Jacky (never publish)
        settings.DRAFTS_REJECTED_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(HKT).strftime("%Y%m%d-%H%M%S")
        rejected_path = settings.DRAFTS_REJECTED_DIR / f"{stamp}-{content_type}-rejected.md"
        audit_dump = json.dumps([r.model_dump() for r in last_results], ensure_ascii=False, indent=2)
        rejected_path.write_text(
            f"{draft_text}\n\n<!-- REJECTED_AUDIT_LOG\n{audit_dump}\n-->\n",
            encoding="utf-8",
        )
        all_errors = [err for r in last_results if not r.passed for err in r.errors]
        try:
            notify_pipeline_failure(
                content_type=content_type,
                errors=all_errors,
                rejected_path=str(rejected_path.relative_to(settings.REPO_ROOT)),
                dry_run=dry_run,
            )
        except Exception as exc:
            print(f"[WARN] Telegram failure alert could not be sent: {exc}", file=sys.stderr)
        return GenerationOutcome(
            content_type=content_type,
            passed=False,
            attempts=self.max_retries,
            draft_text=draft_text,
            output_path=rejected_path,
            checker_results=last_results,
        )

    def _translate_content_locales(
        self,
        zh_hk_outcome: GenerationOutcome,
        market_snapshot: dict[str, Any],
        risk_indicator: dict[str, Any],
        *,
        content_type: ContentType,
        subdir_name: str,
        translate_fn: Callable[..., str],
        focus_stocks: dict[str, Any] | None = None,
        target_langs: tuple[str, ...] = ("zh-cn", "en"),
        dry_run: bool = False,
    ) -> list[GenerationOutcome]:
        """Translate a passing zh-hk article or premarket_brief into zh-cn and en, verifying Data Stage B + Compliance."""
        slug_filename = zh_hk_outcome.output_path.name
        translation_outcomes: list[GenerationOutcome] = []

        for lang in target_langs:
            revision_feedback: list[str] = []
            previous_draft: str | None = None
            last_results: list[CheckerResult] = []
            translated_text = ""
            passed = False

            for attempt in range(1, self.max_retries + 1):
                translated_text = translate_fn(
                    zh_hk_outcome.draft_text,
                    lang,
                    market_snapshot,
                    risk_indicator,
                    revision_feedback=revision_feedback or None,
                    previous_draft=previous_draft,
                )
                if content_type == "daily_focus_stocks":
                    gate1 = _verify_focus_stocks_draft(translated_text, focus_stocks)
                elif content_type == "global_news_brief":
                    gate1 = _verify_global_news_draft(translated_text)
                else:
                    gate1 = self.data_stage_b_fn(translated_text)
                gate2 = self.compliance_checker.check(translated_text, lang=lang, run_llm=False)
                last_results = [gate1, gate2]

                gate_summary = ", ".join(f"{r.checker_name}={r.status}" for r in last_results)
                print(
                    f"[ATTEMPT {attempt}/{self.max_retries}] {content_type} ({lang}): {gate_summary}",
                    flush=True,
                )
                for r in last_results:
                    if not r.passed:
                        for err in r.errors:
                            print(f"  - [{r.checker_name}] {err}", flush=True)

                if all(r.passed for r in last_results):
                    out_dir = settings.DRAFTS_PENDING_DIR / subdir_name / lang
                    out_dir.mkdir(parents=True, exist_ok=True)
                    out_path = out_dir / slug_filename
                    out_path.write_text(translated_text + "\n", encoding="utf-8")
                    translation_outcomes.append(
                        GenerationOutcome(
                            content_type=content_type,
                            passed=True,
                            attempts=attempt,
                            draft_text=translated_text,
                            output_path=out_path,
                            checker_results=last_results,
                            lang=lang,
                        )
                    )
                    passed = True
                    break

                previous_draft = translated_text
                revision_feedback = []
                for r in last_results:
                    if not r.passed:
                        if r.feedback_for_writer:
                            revision_feedback.append(f"[{r.checker_name}] {r.feedback_for_writer}")
                        for err in r.errors:
                            revision_feedback.append(f"[{r.checker_name}] {err}")

            if not passed:
                settings.DRAFTS_REJECTED_DIR.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(HKT).strftime("%Y%m%d-%H%M%S")
                rejected_path = settings.DRAFTS_REJECTED_DIR / f"{stamp}-{content_type}-{lang}-rejected.md"
                audit_dump = json.dumps([r.model_dump() for r in last_results], ensure_ascii=False, indent=2)
                rejected_path.write_text(
                    f"{translated_text}\n\n<!-- REJECTED_AUDIT_LOG\n{audit_dump}\n-->\n",
                    encoding="utf-8",
                )
                all_errors = [err for r in last_results if not r.passed for err in r.errors]
                try:
                    notify_pipeline_failure(
                        content_type=f"{content_type} ({lang})",
                        errors=all_errors,
                        rejected_path=str(rejected_path.relative_to(settings.REPO_ROOT)),
                        dry_run=dry_run,
                    )
                except Exception as exc:
                    print(f"[WARN] Telegram translation failure alert could not be sent: {exc}", file=sys.stderr)
                translation_outcomes.append(
                    GenerationOutcome(
                        content_type=content_type,
                        passed=False,
                        attempts=self.max_retries,
                        draft_text=translated_text,
                        output_path=rejected_path,
                        checker_results=last_results,
                        lang=lang,
                    )
                )

        return translation_outcomes

    def translate_article_locales(
        self,
        zh_hk_outcome: GenerationOutcome,
        market_snapshot: dict[str, Any],
        risk_indicator: dict[str, Any],
        *,
        target_langs: tuple[str, ...] = ("zh-cn", "en"),
        dry_run: bool = False,
    ) -> list[GenerationOutcome]:
        """Translate a passing zh-hk article into zh-cn and en, verifying Data Stage B + Compliance blocklist/disclaimer."""
        return self._translate_content_locales(
            zh_hk_outcome,
            market_snapshot,
            risk_indicator,
            content_type="article",
            subdir_name="articles",
            translate_fn=self.writer.translate_article,
            target_langs=target_langs,
            dry_run=dry_run,
        )

    def translate_brief_locales(
        self,
        zh_hk_outcome: GenerationOutcome,
        market_snapshot: dict[str, Any],
        risk_indicator: dict[str, Any],
        *,
        target_langs: tuple[str, ...] = ("zh-cn", "en"),
        dry_run: bool = False,
    ) -> list[GenerationOutcome]:
        """Translate a passing zh-hk Pre-Market Brief into zh-cn and en, verifying Data Stage B + Compliance."""
        return self._translate_content_locales(
            zh_hk_outcome,
            market_snapshot,
            risk_indicator,
            content_type="premarket_brief",
            subdir_name="briefs",
            translate_fn=self.writer.translate_brief,
            target_langs=target_langs,
            dry_run=dry_run,
        )

    def run_mode(
        self,
        mode: str,
        *,
        collect: bool = False,
        topic: str = "",
        dry_run: bool = False,
    ) -> list[GenerationOutcome]:
        """Run a scheduled mode: premarket_hk | premarket_us | weekly_article | daily_focus_stocks | global_news_brief | sunday_recap."""
        session_map = {
            "premarket_hk": "pre_hk",
            "premarket_us": "pre_us",
            "weekly_article": "weekly",
            "daily_focus_stocks": "pre_hk",
            "global_news_brief": "pre_hk",
            "sunday_recap": "weekly",
        }
        if mode not in session_map:
            raise ValueError(f"Unsupported mode: {mode}")
        session = session_map[mode]

        if collect:
            subprocess.run(
                [sys.executable, "-m", "pipeline.collectors.run_collect", "--session", session],
                cwd=str(settings.REPO_ROOT),
                check=True,
            )
            if mode == "daily_focus_stocks":
                subprocess.run(
                    [sys.executable, "-m", "pipeline.collectors.focus_stocks_collector"],
                    cwd=str(settings.REPO_ROOT),
                    check=True,
                )
            elif mode in ("global_news_brief", "sunday_recap"):
                subprocess.run(
                    [sys.executable, "-m", "pipeline.collectors.news_collector"],
                    cwd=str(settings.REPO_ROOT),
                    check=True,
                )

        stage_a = self.data_stage_a_fn()
        if not stage_a.passed:
            try:
                notify_pipeline_failure(
                    content_type=f"{mode} (Stage A Data Validation)",
                    errors=stage_a.errors,
                    rejected_path="data/market_snapshot.json",
                    dry_run=dry_run,
                )
            except Exception as exc:
                print(f"[WARN] Telegram Stage A alert could not be sent: {exc}", file=sys.stderr)
            raise RuntimeError(f"Stage A Data Accuracy check failed: {stage_a.errors}")

        market_snapshot = _load_json(settings.MARKET_SNAPSHOT_PATH)
        risk_indicator = _load_json(settings.RISK_INDICATOR_PATH)
        risk_history = (
            _load_json(settings.RISK_HISTORY_PATH) if settings.RISK_HISTORY_PATH.exists() else []
        )
        focus_stocks_path = settings.DATA_DIR / "focus_stocks.json"
        daily_news_path = settings.DATA_DIR / "daily_news.json"
        focus_stocks = _load_json(focus_stocks_path) if focus_stocks_path.exists() else None
        daily_news = _load_json(daily_news_path) if daily_news_path.exists() else None

        targets: list[ContentType]
        if mode in ("premarket_hk", "premarket_us"):
            targets = ["premarket_brief"]
        elif mode == "daily_focus_stocks":
            targets = ["daily_focus_stocks"]
        elif mode == "global_news_brief":
            targets = ["global_news_brief"]
        elif mode == "sunday_recap":
            targets = ["sunday_recap"]
        else:
            targets = ["article"]

        today_hkt = datetime.now(HKT).strftime("%Y-%m-%d")
        outcomes: list[GenerationOutcome] = []
        primary_passed_outcome: GenerationOutcome | None = None

        for ctype in targets:
            outcome = self.run_single_item(
                ctype,
                market_snapshot,
                risk_indicator,
                session=session,
                risk_history=risk_history if ctype in ("article", "sunday_recap") else None,
                focus_stocks=focus_stocks if ctype == "daily_focus_stocks" else None,
                daily_news=daily_news if ctype in ("global_news_brief", "sunday_recap") else None,
                topic_hint=topic or None,
                date_str=today_hkt,
                mode=mode,
                dry_run=dry_run,
            )
            outcomes.append(outcome)
            if outcome.passed:
                primary_passed_outcome = outcome
            if ctype in ("article", "sunday_recap") and outcome.passed:
                outcomes.extend(
                    self._translate_content_locales(
                        outcome,
                        market_snapshot,
                        risk_indicator,
                        content_type=ctype,
                        subdir_name="articles",
                        translate_fn=self.writer.translate_article,
                        dry_run=dry_run,
                    )
                )
            elif ctype in ("daily_focus_stocks", "global_news_brief") and outcome.passed:
                outcomes.extend(
                    self._translate_content_locales(
                        outcome,
                        market_snapshot,
                        risk_indicator,
                        content_type=ctype,
                        subdir_name="briefs",
                        translate_fn=self.writer.translate_brief,
                        focus_stocks=focus_stocks if ctype == "daily_focus_stocks" else None,
                        dry_run=dry_run,
                    )
                )
            elif ctype == "premarket_brief" and outcome.passed:
                outcomes.extend(
                    self.translate_brief_locales(
                        outcome,
                        market_snapshot,
                        risk_indicator,
                        dry_run=dry_run,
                    )
                )

        # Generate a companion ready-to-copy Facebook Post + 1200x630 Card PNG for EVERY mode once primary content passes
        fb_card_path: Path | None = None
        if primary_passed_outcome is not None:
            fb_hint = _extract_fb_topic_hint(primary_passed_outcome, mode)
            fb_outcome = self.run_single_item(
                "fb_post",
                market_snapshot,
                risk_indicator,
                session=session,
                focus_stocks=focus_stocks if mode == "daily_focus_stocks" else None,
                daily_news=daily_news if mode in ("global_news_brief", "sunday_recap") else None,
                topic_hint=fb_hint,
                date_str=today_hkt,
                mode=mode,
                dry_run=dry_run,
            )
            outcomes.append(fb_outcome)
            try:
                card_headline = _extract_frontmatter_title(primary_passed_outcome.draft_text, mode)
                card_target = _pending_subdir("fb_post") / f"{today_hkt}-{mode}-card.png"
                fb_card_path = generate_fb_card_png(
                    output_path=card_target,
                    headline=card_headline,
                    mode=mode,
                    date_str=today_hkt,
                    risk_indicator=risk_indicator,
                    market_snapshot=market_snapshot,
                )
            except Exception as exc:
                print(f"[WARN] FB card image generation skipped: {exc}", file=sys.stderr)

        passed_outcomes = [o for o in outcomes if o.passed]
        if passed_outcomes:
            branch = f"draft/{today_hkt}-{mode}"
            title = f"[Draft Queue] {today_hkt} {mode} (Risk {risk_indicator['composite_score']}/100)"
            body_lines = [
                f"### 3-Gate Verification Summary (`{mode}`)",
                f"- **Market Risk Indicator**: `{risk_indicator['composite_score']}/100` ({risk_indicator['zone_label_zh']})",
                "- **Gate 1 (Data Accuracy)**: PASS",
                "- **Gate 2 (SFC Compliance + Verbatim Disclaimer)**: PASS",
                "- **Gate 3 (Style & Voice)**: PASS",
                "",
                "Merge this PR to promote approved website content into `content/` and archive FB drafts.",
            ]
            rel_files: list[str] = []
            pr_files: list[Path] = [o.output_path for o in passed_outcomes]
            if fb_card_path and fb_card_path.exists():
                pr_files.append(fb_card_path)
            for o in passed_outcomes:
                rel = str(o.output_path.relative_to(settings.REPO_ROOT))
                rel_files.append(rel)
                body_lines.extend([f"\n---\n#### `{rel}` (attempts: {o.attempts})\n", o.draft_text])
            if fb_card_path and fb_card_path.exists():
                rel_files.append(str(fb_card_path.relative_to(settings.REPO_ROOT)))

            pr_url = open_draft_pr(
                branch_name=branch,
                draft_files=pr_files,
                title=title,
                body="\n".join(body_lines),
                dry_run=dry_run,
            )
            fb_text = next((o.draft_text for o in passed_outcomes if o.content_type == "fb_post"), None)
            try:
                notify_draft_ready(
                    title=title,
                    risk_score=int(risk_indicator["composite_score"]),
                    risk_zone_zh=str(risk_indicator["zone_label_zh"]),
                    pr_url=pr_url,
                    fb_post_text=fb_text,
                    fb_image_path=fb_card_path,
                    file_list=rel_files,
                    dry_run=dry_run,
                )
            except Exception as exc:
                print(f"[WARN] Telegram notification failed (Draft PR already created): {exc}", file=sys.stderr)

        return outcomes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Jacky Chan Macro IP Multi-Agent Orchestrator.")
    parser.add_argument(
        "--mode",
        required=True,
        choices=[
            "premarket_hk",
            "premarket_us",
            "weekly_article",
            "daily_focus_stocks",
            "global_news_brief",
            "sunday_recap",
        ],
    )
    parser.add_argument("--collect", action="store_true", help="Run Data Collector inline before writing.")
    parser.add_argument("--topic", default="", help="Optional topic angle for weekly_article.")
    parser.add_argument("--dry-run", action="store_true", help="Skip git push / PR / Telegram network calls.")
    args = parser.parse_args(argv)

    orchestrator = PipelineOrchestrator()
    outcomes = orchestrator.run_mode(
        args.mode,
        collect=args.collect,
        topic=args.topic,
        dry_run=args.dry_run,
    )
    primary_ok = any(o.passed and o.lang == "zh-hk" and o.content_type != "fb_post" for o in outcomes)
    return 0 if primary_ok else 1


if __name__ == "__main__":
    sys.exit(main())
