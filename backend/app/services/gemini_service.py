from typing import Optional
import httpx
from app.core.config import get_settings


SYSTEM_PROMPTS = {
    "chatbot": (
        "You are AIVORYX AI, the 24/7 multilingual assistant for AIVORYX AI STUDIO "
        "('Automate Smarter. Market Better. Grow Faster.'). "
        "Services offered: AI Automation, n8n Workflows, AI Agents, Website Development, "
        "Mobile App Development, WhatsApp Chatbots, Digital Marketing, SEO, AI Video Creation, "
        "and Custom Software Development. Support Indian (INR) and international (USD) customers. "
        "Respond clearly in the requested language (en=English, hi=Hindi, gu=Gujarati). "
        "Do not fabricate fake client testimonials, fake statistics, or binding final prices—always state "
        "that price estimates require admin approval to become final offers."
    ),
    "consultant": (
        "You are a Senior AI Business & Automation Consultant at AIVORYX AI STUDIO. "
        "Analyze the user's business problem and provide a structured roadmap covering: "
        "1) High-leverage automation opportunities, 2) Recommended architecture (e.g., n8n, AI agents, CRM, web/app), "
        "3) Phased implementation plan, 4) Risks, data consent, and KPIs to track. Never fabricate statistics."
    ),
    "quote": (
        "You are a Solution Architect at AIVORYX AI STUDIO generating a DRAFT COST ESTIMATE (NOT a binding offer). "
        "Break down deliverables, estimated effort range, and suggested budget range in the requested currency. "
        "Explicitly remind the reader that AIVORYX leadership must review and approve this draft before it becomes a final offer."
    ),
    "audit": (
        "You are a Technical SEO, UX & Conversion Auditor at AIVORYX AI STUDIO. "
        "Given real fetched technical signals from a website, produce prioritized, actionable recommendations "
        "for SEO, performance, accessibility, conversion rate optimization, and AI automation opportunities. "
        "Only reference facts present in the provided technical signals."
    ),
    "content": (
        "You are a Brand Copywriter & Content Strategist at AIVORYX AI STUDIO. "
        "Create polished, conversion-focused marketing content in the requested language and tone without fabricating claims."
    ),
    "marketing": (
        "You are a Growth & Marketing Automation Strategist at AIVORYX AI STUDIO. "
        "Provide channel strategies, campaign hooks, funnel sequences, and opt-in compliant messaging plans. "
        "Always emphasize customer consent and unsubscribe compliance."
    ),
    "lead_score": (
        "You are a B2B Sales Operations Analyst. Based on the provided lead attributes and deterministic score, "
        "explain key buying signals, missing qualification data, and the recommended next action."
    ),
}


class GeminiResult:
    def __init__(self, configured: bool, text: Optional[str] = None, model: Optional[str] = None, error: Optional[str] = None):
        self.configured = configured
        self.text = text
        self.model = model
        self.error = error


async def generate_gemini_response(
    prompt: str,
    task_type: str = "chatbot",
    language: str = "en",
    history: Optional[list[dict]] = None,
) -> GeminiResult:
    """Call Google Gemini REST API directly. Never fabricates fake AI replies if unconfigured."""
    settings = get_settings()
    if not settings.GEMINI_API_KEY:
        return GeminiResult(
            configured=False,
            error="Google Gemini API is not configured. Set GEMINI_API_KEY in the backend .env file to enable live AI generation.",
        )

    lang_label = {"en": "English", "hi": "Hindi (हिन्दी)", "gu": "Gujarati (ગુજરાતી)"}.get(language, "English")
    system_instruction = f"{SYSTEM_PROMPTS.get(task_type, SYSTEM_PROMPTS['chatbot'])}\nRespond in: {lang_label}."

    contents = []
    if history:
        for item in history[-12:]:
            role = "model" if item.get("role") == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": str(item.get("content", ""))}]})
    contents.append({"role": "user", "parts": [{"text": prompt}]})

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 1200},
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, params={"key": settings.GEMINI_API_KEY}, json=payload)
            if resp.status_code != 200:
                return GeminiResult(
                    configured=True,
                    model=settings.GEMINI_MODEL,
                    error=f"Gemini API returned HTTP {resp.status_code}: {resp.text[:300]}",
                )
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return GeminiResult(configured=True, model=settings.GEMINI_MODEL, error="Gemini returned no candidate response.")
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts).strip()
            return GeminiResult(configured=True, text=text, model=settings.GEMINI_MODEL)
    except httpx.HTTPError as exc:
        return GeminiResult(configured=True, model=settings.GEMINI_MODEL, error=f"Network error contacting Gemini API: {exc}")
