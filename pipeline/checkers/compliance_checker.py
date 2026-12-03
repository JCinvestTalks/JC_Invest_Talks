"""Gate 2 — SFC Compliance Checker (Deterministic Hard Rules + Verbatim Disclaimer + Independent Gemini Audit)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from pipeline import settings
from pipeline.checkers.schemas import CheckerResult

# Layer A: Zero-tolerance hard blocklist patterns (SFC & Personal Brand Redlines)
FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "Forbidden financial institution / insurance brand mention",
        re.compile(r"(雲鋒金融|雲鋒|萬通保險|萬通|YF\s*Life|Yunfeng)", re.IGNORECASE),
    ),
    (
        "Sell-side product promotion / solicitation",
        re.compile(r"(儲蓄險|保單方案|開戶優惠|開戶獎賞|迎新優惠|私訊領取|PM\s*我|聯絡我開戶|免費領取方案)", re.IGNORECASE),
    ),
    (
        "Target price or specific buy/sell trading level",
        re.compile(r"(目標價|上望\s*\d|下看\s*\d|買入價|沽出價|入場價|止蝕位|止賺位|止損位|建議買入|建議沽出|現價買入|逢低吸納|強力買入)", re.IGNORECASE),
    ),
    (
        "Guaranteed return or misleading claim",
        re.compile(r"(必賺|穩賺|保證回報|無風險回報|零風險回報|穩贏|翻倍秘訣|抄底良機)", re.IGNORECASE),
    ),
]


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
        enable_llm: bool = True,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model or settings.COMPLIANCE_MODEL
        self._client = client
        self.enable_llm = enable_llm

    @property
    def client(self) -> Any:
        if self._client is None:
            if not self.api_key:
                raise RuntimeError("GEMINI_API_KEY is required for LLM compliance audit.")
            from google import genai

            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def check_hard_rules(self, text: str) -> tuple[list[str], dict[str, Any]]:
        """Run deterministic regex blocklist and exact verbatim disclaimer verification."""
        errors: list[str] = []
        matched_rules: list[str] = []

        for label, pattern in FORBIDDEN_PATTERNS:
            matches = pattern.findall(text)
            if matches:
                unique_hits = sorted({m if isinstance(m, str) else "".join(m) for m in matches})
                errors.append(f"[HARD_BLOCK] {label}: {', '.join(unique_hits)}")
                matched_rules.append(label)

        disclaimer = settings.load_disclaimer()
        disclaimer_present = disclaimer in text
        if not disclaimer_present:
            errors.append(
                "[DISCLAIMER_MISSING] Exact verbatim mandatory SFC disclaimer from prompts/disclaimer.txt is missing or altered."
            )

        return errors, {
            "hard_rule_hits": matched_rules,
            "disclaimer_exact_match": disclaimer_present,
        }

    def check_with_llm(self, text: str) -> tuple[bool, list[str], str]:
        """Run independent Gemini LLM semantic compliance audit."""
        system_prompt = settings.load_prompt("checker_compliance.md")
        try:
            from google.genai import types

            gen_config: Any = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.0,
            )
        except ImportError:
            gen_config = {"system_instruction": system_prompt, "temperature": 0.0}
        response = self.client.models.generate_content(
            model=self.model,
            contents=f"請審核以下草稿內容是否完全符合香港 SFC 合規要求：\n\n{text}",
            config=gen_config,
        )
        parsed = _extract_json_object(response.text or "")
        passed = bool(parsed.get("passed", False))
        violations = [str(v) for v in parsed.get("violations", [])]
        feedback = str(parsed.get("feedback_for_writer", "")).strip()
        return passed, violations, feedback

    def check(self, text: str) -> CheckerResult:
        """Execute Layer A (hard rules + disclaimer) and optionally Layer B (independent LLM)."""
        errors, details = self.check_hard_rules(text)
        feedback_parts: list[str] = []

        if errors:
            feedback_parts.append(
                "必須立即移除所有違規詞彙（禁止提及雲鋒/萬通/YF Life、任何目標價/買入價/止蝕/必賺/開戶推銷），並確保文末一字不差附上標準免責聲明。"
            )

        if self.enable_llm and (self._client is not None or self.api_key):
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
