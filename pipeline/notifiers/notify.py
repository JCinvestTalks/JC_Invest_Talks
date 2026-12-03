"""Telegram Bot notifier for Draft Queue approvals and failure alerts."""

from __future__ import annotations

import re
import requests

from pipeline import settings


def normalize_telegram_chat_id(raw_chat_id: str) -> str:
    """Normalize Telegram channel/group identifiers (e.g. 't.me/JCinvestTalks' -> '@JCinvestTalks')."""
    cleaned = raw_chat_id.strip()
    if not cleaned:
        return ""
    m = re.match(r"^(?:https?://)?t\.me/([^/?#]+)", cleaned, re.IGNORECASE)
    if m:
        handle = m.group(1).lstrip("@")
        return f"@{handle}"
    return cleaned


def send_telegram_message(text: str, *, dry_run: bool = False) -> bool:
    """Send a message to Jacky's Telegram chat. Returns True on success."""
    if dry_run:
        return True
    chat_id = normalize_telegram_chat_id(settings.TELEGRAM_CHAT_ID)
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    # Telegram message limit is 4096 chars; split safely if needed
    chunks = [text[i : i + 3900] for i in range(0, len(text), 3900)] or [text]
    for chunk in chunks:
        resp = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": chunk,
                "disable_web_page_preview": True,
            },
            timeout=15,
        )
        resp.raise_for_status()
    return True


def notify_draft_ready(
    *,
    title: str,
    risk_score: int,
    risk_zone_zh: str,
    pr_url: str | None,
    fb_post_text: str | None = None,
    dry_run: bool = False,
) -> bool:
    """Send a Draft Queue notification with 1-click PR link and ready-to-copy FB text."""
    lines = [
        f"📋 【待審批草稿已就緒】{title}",
        f"🌡️ 市場風險溫度計：{risk_score}/100（{risk_zone_zh}）",
        "✅ 3 重審核全數通過：數據精確性 PASS | SFC 合規 PASS | 語氣風格 PASS",
    ]
    if pr_url:
        lines.append(f"🔗 1-Click 審批 / Merge PR：{pr_url}")
    if fb_post_text:
        lines.extend(
            [
                "",
                "——— 以下為今日 Facebook 貼文（可直接複製發佈）———",
                fb_post_text,
            ]
        )
    return send_telegram_message("\n".join(lines), dry_run=dry_run)


def notify_pipeline_failure(
    *,
    content_type: str,
    errors: list[str],
    rejected_path: str,
    dry_run: bool = False,
) -> bool:
    """Notify Jacky when a draft fails 3-checker verification after MAX_RETRIES."""
    error_lines = "\n".join(f"- {e}" for e in errors[:10])
    msg = (
        f"⚠️ 【草稿審核未通過 — 已攔截發佈】\n"
        f"類型：{content_type}\n"
        f"已達最大重試次數 ({settings.MAX_RETRIES})，草稿已存檔於：`{rejected_path}`\n\n"
        f"主要原因：\n{error_lines}"
    )
    return send_telegram_message(msg, dry_run=dry_run)
