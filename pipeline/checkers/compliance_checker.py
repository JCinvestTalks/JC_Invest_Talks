"""Gate 2 — SFC Compliance Checker (Deterministic Hard Rules + Verbatim Disclaimer + Independent Gemini Audit)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from pipeline import settings
from pipeline.llm_client import generate_text
from pipeline.checkers.schemas import CheckerResult

# Layer A: Zero-tolerance hard blocklist patterns (SFC & Personal Brand Redlines)
FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "Forbidden financial institution / insurance brand mention",
        re.compile(r"(雲鋒金融|雲鋒|云锋金融|云锋|萬通保險|萬通|万通保险|万通|YF\s*Life|Yunfeng)", re.IGNORECASE),
    ),
    (
        "Sell-side product promotion / solicitation",
        re.compile(
            r"(儲蓄險|储蓄险|保單方案|保单方案|開戶優惠|开户优惠|開戶獎賞|开户奖赏|迎新優惠|私訊領取|私信领取|PM\s*我|聯絡我開戶|免费领取方案|免費領取方案)",
            re.IGNORECASE,
        ),
    ),
    (
        "Target price or specific buy/sell trading level",
        re.compile(
            r"(目標價|目标价|上望\s*\d|下看\s*\d|買入價|买入价|沽出價|卖出价|入場價|入场价|止蝕位|止賺位|止損位|止损位|止盈位|建議買入|建议买入|建議沽出|建议卖出|現價買入|现价买入|逢低吸納|逢低吸纳|強力買入|强力买入)",
            re.IGNORECASE,
        ),
    ),
    (
        "Guaranteed return or misleading claim",
        re.compile(r"(必賺|必赚|穩賺|稳赚|保證回報|保证回报|無風險回報|无风险回报|零風險回報|零风险回报|穩贏|稳赢|翻倍秘訣|抄底良機|guaranteed\s+returns?)", re.IGNORECASE),
    ),
    (
        "SFC Finfluencer directive / advisory / predictive wording (CJK)",
        re.compile(
            r"(買方宜|买方宜|投資者宜|投资者宜|建議投資者|建议投资者|建議減倉|建议减仓|建議加倉|建议加仓|建議買入|建议买入|建議賣出|建议卖出|"
            r"應該買|应该买|應該賣|应该卖|應該減倉|应该减仓|應該加倉|应该加仓|應當|应当|必須買|必须买|必須賣|必须卖|"
            r"適合買入|适合买入|適合逐步加碼|适合逐步加码|適合加碼|适合加码|適合減持|适合减持|適合清倉|适合清仓|"
            r"不妨買|不妨买|不妨考慮|不妨考虑|可以考慮買|可以考虑买|可以考慮賣|可以考虑卖|抄底|必定見頂|必定见顶|保本|低風險進攻|低风险进攻)"
        ),
    ),
    (
        "SFC Finfluencer directive / advisory / predictive wording (EN)",
        re.compile(
            r"\b(investors?\s+should|we\s+recommend|we\s+advise|accumulate|overweight|underweight|guaranteed\s+returns?|must\s+buy|must\s+sell)\b",
            re.IGNORECASE,
        ),
    ),
]

_STANDALONE_ADVICE_RE = re.compile(r"(建議|建议)")
_NEGATION_WINDOW_RE = re.compile(
    r"(不構成|不构成|並不構成|并不构成|並非|并非|非投資|非投资|絕不提供|绝不提供|無任何|无任何|沒有任何|没有任何)"
)

LOCALIZED_DISCLAIMERS: dict[str, str] = {
    "zh-cn": (
        "免责声明：本网站／专页／频道上之资讯仅供一般参考及市场教育用途。其并不构成任何法律、税务或投资意见，"
        "亦不构成对任何人士发出进行当中所述之任何证券购入、购买或认购之邀请、要约、建议或招揽。"
        "过往表现并非未来业绩之指标，投资涉及风险，作出任何财务或架构决定前，请咨询独立专业顾问。"
    ),
    "en": (
        "Disclaimer: The information on this website, page, or channel is provided for general reference and market "
        "education purposes only. It does not constitute legal, tax, or investment advice, nor does it constitute an "
        "invitation, offer, recommendation, or solicitation to any person to acquire, purchase, or subscribe for any "
        "securities mentioned herein. Past performance is not indicative of future results. Investing involves risk; "
        "please consult an independent professional advisor before making any financial or structuring decisions."
    ),
}


def _normalize_disclaimer_spacing(text: str) -> str:
    """Tolerate an optional space right after '免責聲明：' or '免责声明：'."""
    return re.sub(r"(免[責责][聲声]明：)\s+", r"\1", text)


def get_expected_disclaimer(lang: str = "zh-hk") -> str:
    """Return the exact mandatory SFC disclaimer string for the given locale."""
    if lang == "zh-hk":
        return settings.load_disclaimer()
    if lang in LOCALIZED_DISCLAIMERS:
        return LOCALIZED_DISCLAIMERS[lang]
    raise ValueError(f"Unsupported disclaimer lang: {lang}")


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract a JSON object from an LLM response (handles markdown fences)."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(0)
    return json.loads(cleaned)


class ComplianceChecker:
    """Two-layer SFC Compliance Checker: deterministic hard rules + independent LLM audit."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        client: Any | None = None,
        provider: str | None = None,
        enable_llm: bool = True,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self._client = client
        self.provider = provider
        self.enable_llm = enable_llm

    def check_hard_rules(self, text: str, *, lang: str = "zh-hk") -> tuple[list[str], dict[str, Any]]:
        """Run deterministic regex blocklist (on body excluding disclaimer) and verbatim disclaimer verification."""
        errors: list[str] = []
        matched_rules: list[str] = []

        normalized_text = _normalize_disclaimer_spacing(text)
        disclaimer = _normalize_disclaimer_spacing(get_expected_disclaimer(lang))
        disclaimer_present = disclaimer in normalized_text
        if not disclaimer_present:
            errors.append(
                f"[DISCLAIMER_MISSING] Exact verbatim mandatory SFC disclaimer for lang='{lang}' is missing or altered."
            )

        # Strip verbatim disclaimer text before scanning advisory/directive keywords to prevent false positives
        scan_body = normalized_text.replace(disclaimer, "")

        for label, pattern in FORBIDDEN_PATTERNS:
            matches = pattern.findall(scan_body)
            if matches:
                unique_hits = sorted({m if isinstance(m, str) else "".join(m) for m in matches})
                errors.append(f"[HARD_BLOCK] {label}: {', '.join(unique_hits)}")
                matched_rules.append(label)

        # Standalone '建議'/'建议' check with 12-char negation window (allows '不構成任何投資建議', blocks '建議減倉')
        unnegated_advice: list[str] = []
        for m in _STANDALONE_ADVICE_RE.finditer(scan_body):
            prefix = scan_body[max(0, m.start() - 12) : m.start()]
            if not _NEGATION_WINDOW_RE.search(prefix):
                snippet = scan_body[max(0, m.start() - 4) : min(len(scan_body), m.end() + 6)].strip()
                unnegated_advice.append(snippet)
        if unnegated_advice:
            label = "SFC Finfluencer standalone advisory wording ('建議'/'建议')"
            errors.append(f"[HARD_BLOCK] {label}: {', '.join(sorted(set(unnegated_advice))[:5])}")
            matched_rules.append(label)

        return errors, {
            "lang": lang,
            "hard_rule_hits": matched_rules,
            "disclaimer_exact_match": disclaimer_present,
        }

    def check_with_llm(self, text: str) -> tuple[bool, list[str], str]:
        """Run independent LLM semantic compliance audit via unified llm_client."""
        system_prompt = settings.load_prompt("checker_compliance.md")
        raw_text = generate_text(
            system_prompt,
            f"請審核以下草稿內容是否完全符合香港 SFC 合規要求：\n\n{text}",
            temperature=0.0,
            json_mode=True,
            model_override=self.model,
            provider=self.provider,
            client=self._client,
            api_key=self.api_key,
        )
        parsed = _extract_json_object(raw_text)
        passed = bool(parsed.get("passed", False))
        violations = [str(v) for v in parsed.get("violations", [])]
        feedback = str(parsed.get("feedback_for_writer", "")).strip()
        return passed, violations, feedback

    def check(self, text: str, *, lang: str = "zh-hk", run_llm: bool | None = None) -> CheckerResult:
        """Execute Layer A (hard rules + disclaimer) and optionally Layer B (independent LLM)."""
        errors, details = self.check_hard_rules(text, lang=lang)
        feedback_parts: list[str] = []

        if errors:
            feedback_parts.append(
                "必須立即移除所有違規或指令性詞彙（禁止提及雲鋒/云锋/萬通/万通/YF Life、任何目標價/買入價/止蝕/必賺/開戶推銷，"
                "以及『買方宜』『建議』『應該』『適合買入/加碼/減持』『抄底』『低風險進攻』『should/recommend/accumulate』等操作建議字眼），"
                "請改寫為客觀買方研究觀察語氣（如『市場結構』『跨資產訊號』『機構買方一般會』『買方風險管理框架通常著重』），並確保文末一字不差附上對應語言的標準免責聲明。"
            )

        use_llm = self.enable_llm if run_llm is None else run_llm
        has_creds = self._client is not None or bool(self.api_key) or settings.has_llm_credentials(self.provider)
        if use_llm and has_creds:
            try:
                llm_passed, llm_violations, llm_feedback = self.check_with_llm(text)
                details["llm_audit_ran"] = True
                details["llm_passed"] = llm_passed
                if not llm_passed:
                    for v in llm_violations or ["Independent LLM compliance auditor flagged a violation."]:
                        errors.append(f"[LLM_AUDIT] {v}")
                    if llm_feedback:
                        feedback_parts.append(llm_feedback)
            except Exception as exc:  # Fail-closed on compliance error
                details["llm_audit_ran"] = True
                details["llm_error"] = str(exc)
                errors.append(f"[LLM_AUDIT_ERROR] Compliance LLM audit failed closed: {exc}")
                feedback_parts.append("合規審核系統異常，請重新檢查內容合規性後再試。")
        else:
            details["llm_audit_ran"] = False

        status = "PASS" if not errors else "FAIL"
        return CheckerResult(
            checker_name="compliance",
            status=status,
            errors=errors,
            feedback_for_writer=" ".join(feedback_parts).strip(),
            details=details,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Gate 2 SFC Compliance Checker on Markdown/text files.")
    parser.add_argument("files", nargs="+", help="Path(s) to draft or content Markdown files.")
    parser.add_argument("--skip-llm", action="store_true", help="Run deterministic hard rules & verbatim disclaimer only.")
    args = parser.parse_args(argv)

    checker = ComplianceChecker(enable_llm=not args.skip_llm)
    overall_ok = True
    for file_arg in args.files:
        path = Path(file_arg)
        text = path.read_text(encoding="utf-8")
        result = checker.check(text)
        print(f"[{result.status}] {path}: {json.dumps(result.model_dump(), ensure_ascii=False)}")
        if not result.passed:
            overall_ok = False
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
