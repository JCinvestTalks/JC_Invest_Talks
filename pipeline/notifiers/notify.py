"""Telegram Bot notifier for Draft Queue approvals and failure alerts."""

from __future__ import annotations

from pathlib import Path
import logging
import re

import requests

from pipeline import settings

logger = logging.getLogger(__name__)

TELEGRAM_MAX_LEN = 4000


def normalize_telegram_chat_id(raw_chat_id: str) -> str:
    """Normalize Telegram channel/group identifiers (e.g. 't.me/JCinvestTalks' -> '@JCinvestTalks')."""
    cleaned = raw_chat_id.strip()
    if not cleaned:
        return ""
    m = re.match(r"^(?:https?://)?t\.me/([^/?#]+)", cleaned, re.IGNORECASE)
    if m:
        handle = m.group(1).lstrip("@")
        return f"@{handle}"
    # If it's a bare username (letters/underscores, not numeric ID and not starting with @), prepend '@'
    if not cleaned.startswith("@") and not re.fullmatch(r"-?\d+", cleaned):
        return f"@{cleaned}"
    return cleaned


def _get_bot_username(token: str) -> str | None:
    """Query Telegram getMe to identify the active bot username (never logs token)."""
    try:
        resp = requests.get(
            f"https://api.telegram.org/bot{token}/getMe",
            timeout=10,
        )
        if resp.status_code >= 400:
            return None
        payload = resp.json()
        result = payload.get("result") if isinstance(payload, dict) else None
        if isinstance(result, dict) and result.get("username"):
            return str(result["username"])
    except Exception:
        return None
    return None


def _discover_telegram_chat_id(token: str) -> str | None:
    """Query Telegram getUpdates (newest first) to auto-discover a numeric chat_id. Never logs token."""
    try:
        resp = requests.get(
            f"https://api.telegram.org/bot{token}/getUpdates",
            timeout=15,
        )
        if resp.status_code >= 400:
            return None
        payload = resp.json()
        updates = payload.get("result") if isinstance(payload, dict) else None
        if not isinstance(updates, list):
            return None
        for upd in reversed(updates):
            if not isinstance(upd, dict):
                continue
            for key in ("message", "channel_post", "my_chat_member"):
                obj = upd.get(key)
                if isinstance(obj, dict):
                    chat = obj.get("chat")
                    if isinstance(chat, dict) and chat.get("id") is not None:
                        return str(chat["id"])
    except Exception as exc:
        logger.warning("Telegram getUpdates auto-discovery failed: %s", exc)
    return None


def send_telegram_message(text: str, *, dry_run: bool = False) -> bool:
    """Send a plain-text message to Jacky's Telegram chat. Returns True on success.

    Plain text (no parse_mode) prevents 400 Bad Request entity parsing errors on raw Markdown.
    If sendMessage returns HTTP 400 'chat not found', automatically queries getUpdates to
    discover the newest numeric chat_id and retries once. Never logs the bot token.
    """
    if dry_run:
        return True
    chat_id = normalize_telegram_chat_id(settings.TELEGRAM_CHAT_ID)
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        logger.warning("Telegram notification skipped: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not configured.")
        return False

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    safe_text = text.strip()
    if len(safe_text) > TELEGRAM_MAX_LEN:
        safe_text = safe_text[: TELEGRAM_MAX_LEN - 20].rstrip() + "\n...(見 PR 全文)"

    resp = requests.post(
        url,
        json={
            "chat_id": chat_id,
            "text": safe_text,
            "disable_web_page_preview": True,
        },
        timeout=15,
    )
    if resp.status_code == 400 and "chat not found" in (resp.text or "").lower():
        discovered_chat_id = _discover_telegram_chat_id(settings.TELEGRAM_BOT_TOKEN)
        if discovered_chat_id and discovered_chat_id != chat_id:
            retry_resp = requests.post(
                url,
                json={
                    "chat_id": discovered_chat_id,
                    "text": safe_text,
                    "disable_web_page_preview": True,
                },
                timeout=15,
            )
            if retry_resp.status_code < 400:
                print(
                    f"[OK] Telegram delivered via auto-discovered chat_id={discovered_chat_id}. "
                    f"Tip: update TELEGRAM_CHAT_ID secret to {discovered_chat_id}.",
                    flush=True,
                )
                return True
            resp = retry_resp
            chat_id = discovered_chat_id
        elif not discovered_chat_id:
            bot_username = _get_bot_username(settings.TELEGRAM_BOT_TOKEN)
            if bot_username:
                print(
                    f"[HINT] Active TELEGRAM_BOT_TOKEN belongs to @{bot_username} "
                    f"(open https://t.me/{bot_username} in Telegram and tap Start).",
                    flush=True,
                )

    if resp.status_code >= 400:
        detail = (resp.text or "")[:300]
        logger.warning(
            "Telegram sendMessage failed (HTTP %s, chat_id=%s): %s",
            resp.status_code,
            chat_id,
            detail,
        )
        raise RuntimeError(f"Telegram API HTTP {resp.status_code} (chat_id={chat_id}): {detail}")
    return True


def send_telegram_photo(
    photo_path: Path,
    *,
    caption: str = "",
    dry_run: bool = False,
) -> bool:
    """Send a PNG/JPG image directly to Jacky's Telegram chat via sendPhoto."""
    if dry_run:
        return True
    if not photo_path or not photo_path.exists():
        return False
    chat_id = normalize_telegram_chat_id(settings.TELEGRAM_CHAT_ID)
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendPhoto"
    safe_caption = caption.strip()[:950]

    def _post_photo(target_chat: str) -> requests.Response:
        with photo_path.open("rb") as fh:
            return requests.post(
                url,
                data={"chat_id": target_chat, "caption": safe_caption},
                files={"photo": (photo_path.name, fh, "image/png")},
                timeout=25,
            )

    resp = _post_photo(chat_id)
    if resp.status_code == 400 and "chat not found" in (resp.text or "").lower():
        discovered = _discover_telegram_chat_id(settings.TELEGRAM_BOT_TOKEN)
        if discovered and discovered != chat_id:
            retry_resp = _post_photo(discovered)
            if retry_resp.status_code < 400:
                return True
            resp = retry_resp
    if resp.status_code >= 400:
        logger.warning("Telegram sendPhoto failed (HTTP %s): %s", resp.status_code, (resp.text or "")[:240])
        return False
    return True


def notify_draft_ready(
    *,
    title: str,
    risk_score: int,
    risk_zone_zh: str,
    pr_url: str | None,
    fb_post_text: str | None = None,
    fb_image_path: Path | None = None,
    file_list: list[str] | None = None,
    dry_run: bool = False,
) -> bool:
    """Send Telegram notifications:
    1) Concise Draft PR approval summary (mode, Risk Score, 3-Gate PASS badge, clickable PR URL, file list).
    2) Branded 1200x630 Facebook Card Image (sendPhoto) ready to save on mobile.
    3) Pure ready-to-copy Facebook Post text + Hashtags + Disclaimer ONLY for 1-tap mobile copy-paste.
    """
    lines = [
        f"📋 【待審批草稿已就緒】{title}",
        f"🌡️ 市場風險溫度計：{risk_score}/100（{risk_zone_zh}）",
        "✅ 3 重審核全數通過：數據精確性 PASS | SFC 合規 PASS | 語氣風格 PASS",
    ]
    if pr_url:
        lines.append(f"🔗 1-Click 審批 / Merge PR：{pr_url}")
    if file_list:
        lines.append("📄 草稿檔案：")
        for fpath in file_list:
            lines.append(f"• {fpath}")
    if fb_post_text:
        lines.append("👇 下方已附上 Facebook 配圖及純文字貼文（含 Hashtags），手機可直接儲存圖片並一鍵複製貼上。")

    ok_summary = send_telegram_message("\n".join(lines), dry_run=dry_run)
    if fb_image_path and fb_image_path.exists():
        try:
            send_telegram_photo(
                fb_image_path,
                caption="🖼️ Facebook 貼文配圖（長按或點擊右上角即可儲存至手機相簿）",
                dry_run=dry_run,
            )
        except Exception as exc:
            logger.warning("Telegram sendPhoto encountered non-fatal error: %s", exc)
    if fb_post_text and fb_post_text.strip():
        ok_fb = send_telegram_message(fb_post_text.strip(), dry_run=dry_run)
        return ok_summary and ok_fb
    return ok_summary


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
        f"已達最大重試次數 ({settings.MAX_RETRIES})，草稿已存檔於：{rejected_path}\n\n"
        f"主要原因：\n{error_lines}"
    )
    return send_telegram_message(msg, dry_run=dry_run)
