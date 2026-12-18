import base64
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pipeline.llm_client import generate_text, resolve_provider

BASE_DIR = Path(__file__).resolve().parent
BRIEF_PATH = BASE_DIR / "content-brief.md"
HISTORY_PATH = BASE_DIR / "post-history.md"
OUT_IMAGE_PATH = BASE_DIR / "latest_illustration.png"


def http_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 90) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from {url}: {body}") from e


def _parse_json_response(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def generate_post_and_prompt(brief: str, history: str, custom_topic: str) -> dict:
    topic_hint = (
        f"Use this specific topic angle: {custom_topic}"
        if custom_topic
        else "Pick a fresh topic from the active pillars in the brief that has NOT been covered recently in the post history."
    )

    system_prompt = (
        "You are an institutional wealth management and private markets content strategist. "
        "Follow every compliance rule in the brief strictly: NO company name or logo anywhere, "
        "and include the mandatory Professional Investors only disclaimer in both English and Simplified Chinese. "
        "Return ONLY valid JSON with no markdown fences."
    )

    user_prompt = f"""{topic_hint}

Return STRICT JSON with these exact keys:
{{
  "topic": "Short 4-8 word topic title",
  "english_post": "Full English LinkedIn post (3-5 short, scannable paragraphs, 100-180 words, ending with the exact English Professional Investors disclaimer from the brief. NO company name or logo.)",
  "chinese_post": "Full Simplified Chinese (简体中文) LinkedIn post (3-5 short, scannable paragraphs, 180-300 characters, ending with the exact Simplified Chinese Professional Investors disclaimer from the brief. NO company name or logo.)",
  "image_prompt": "Detailed prompt for a 1:1 minimalist black-and-white pencil/ink editorial cartoon illustration (New Yorker / financial editorial style) on a clean white background with a witty short caption capturing the post's insight. STRICTLY NO company name, NO logo, NO watermark."
}}

--- CONTENT BRIEF ---
{brief}

--- RECENT POST HISTORY ---
{history[-4000:]}
"""
    provider = resolve_provider()
    print(f"Using resolved LLM provider: {provider}")
    raw = generate_text(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.7,
        json_mode=True,
    )
    return _parse_json_response(raw)


def generate_editorial_image(image_prompt: str, out_path: Path) -> bool:
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    # 1. Try Gemini AI Studio (AIza...) or Vertex Express (AQ.)
    if gemini_key:
        if gemini_key.startswith("AQ."):
            urls = [
                f"https://aiplatform.googleapis.com/v1/publishers/google/models/gemini-2.5-flash-image:generateContent?key={gemini_key}",
            ]
        else:
            urls = [
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={gemini_key}",
            ]
        payload = {
            "contents": [{"parts": [{"text": image_prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"]},
        }
        for url in urls:
            try:
                res = http_json(url, payload, timeout=120)
                for part in res.get("candidates", [{}])[0].get("content", {}).get("parts", []):
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        out_path.write_bytes(base64.b64decode(inline["data"]))
                        return True
            except Exception as exc:
                print(f"Gemini image endpoint failed ({exc})")

        # Imagen 3 fallback for AIza keys
        if gemini_key.startswith("AIza"):
            try:
                imagen_url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key={gemini_key}"
                imagen_payload = {
                    "instances": [{"prompt": image_prompt}],
                    "parameters": {"sampleCount": 1, "aspectRatio": "1:1"},
                }
                res = http_json(imagen_url, imagen_payload, timeout=120)
                b64 = res["predictions"][0]["bytesBase64Encoded"]
                out_path.write_bytes(base64.b64decode(b64))
                return True
            except Exception as exc:
                print(f"Imagen fallback failed: {exc}")

    # 2. Try OpenAI Images if a direct OpenAI key is configured
    if openai_key and not openai_key.startswith(("sk-or-", "gsk_")):
        try:
            res = http_json(
                "https://api.openai.com/v1/images/generations",
                {"model": "gpt-image-1", "prompt": image_prompt, "size": "1024x1024"},
                headers={"Authorization": f"Bearer {openai_key}"},
                timeout=120,
            )
            b64 = res["data"][0].get("b64_json")
            if b64:
                out_path.write_bytes(base64.b64decode(b64))
                return True
        except Exception as exc:
            print(f"OpenAI image fallback failed: {exc}")

    # 3. Guaranteed zero-key fallback via Pollinations.ai (Flux)
    try:
        encoded = urllib.parse.quote(image_prompt, safe="")
        pollinations_url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true&model=flux"
        req = urllib.request.Request(
            pollinations_url,
            headers={"User-Agent": "Mozilla/5.0"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            img_bytes = resp.read()
            if len(img_bytes) > 5000:
                out_path.write_bytes(img_bytes)
                return True
    except Exception as exc:
        print(f"Pollinations image fallback failed: {exc}")

    return False


def send_telegram_photo(token: str, chat_id: str, photo_path: Path, caption: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    boundary = uuid.uuid4().hex
    file_bytes = photo_path.read_bytes()
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'.encode("utf-8"),
        f'--{boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n{caption[:1024]}\r\n'.encode("utf-8"),
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{photo_path.name}"\r\n'
            f"Content-Type: image/png\r\n\r\n"
        ).encode("utf-8")
        + file_bytes
        + b"\r\n",
        f"--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        if not res.get("ok"):
            raise RuntimeError(f"Telegram sendPhoto error: {res}")


def send_telegram_message(token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    res = http_json(url, {"chat_id": chat_id, "text": text})
    if not res.get("ok"):
        raise RuntimeError(f"Telegram sendMessage error: {res}")


def main() -> None:
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    custom_topic = os.environ.get("CUSTOM_TOPIC", "").strip()

    if not tg_token or not tg_chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not set.")

    brief = BRIEF_PATH.read_text(encoding="utf-8")
    history = HISTORY_PATH.read_text(encoding="utf-8") if HISTORY_PATH.exists() else ""

    print("Generating bilingual LinkedIn PI post and editorial cartoon prompt...")
    result = generate_post_and_prompt(brief, history, custom_topic)
    topic = result["topic"].strip()
    en_post = result["english_post"].strip()
    zh_post = result["chinese_post"].strip()
    img_prompt = result["image_prompt"].strip()

    print(f"Selected topic: {topic}")
    print("Generating editorial cartoon illustration...")
    has_image = generate_editorial_image(img_prompt, OUT_IMAGE_PATH)

    if has_image:
        send_telegram_photo(tg_token, tg_chat_id, OUT_IMAGE_PATH, f"LinkedIn PI Illustration — {topic}")
        print("Sent illustration photo to Telegram.")
    else:
        print("Warning: Could not generate image with configured keys; sending text drafts + image prompt.")
        send_telegram_message(
            tg_token,
            tg_chat_id,
            f"🎨 Editorial Cartoon Prompt (for {topic}):\n{img_prompt}",
        )

    en_msg = f"📋 LinkedIn PI Draft (EN) — {topic}\n────────────────────\n{en_post}"
    zh_msg = f"📋 LinkedIn PI Draft (简体中文) — {topic}\n────────────────────\n{zh_post}"
    send_telegram_message(tg_token, tg_chat_id, en_msg)
    send_telegram_message(tg_token, tg_chat_id, zh_msg)
    print("Sent English and Simplified Chinese drafts to Telegram.")

    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d")
    entry = f"\n## {today} — {topic}\n- **EN:** {en_post.splitlines()[0]}\n- **ZH:** {zh_post.splitlines()[0]}\n"
    with HISTORY_PATH.open("a", encoding="utf-8") as f:
        f.write(entry)
    print("Updated post-history.md.")


if __name__ == "__main__":
    main()
