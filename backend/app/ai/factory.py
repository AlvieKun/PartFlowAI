"""AI Service factory — selects the right provider based on configuration.

Usage:
    from app.ai.factory import get_ai_service
    ai = get_ai_service()
    result = await ai.extract_requirements(text)
"""

from app.ai.base import AIService
from app.config import get_settings


_cached_service: AIService | None = None

def get_ai_service() -> AIService:
    """Return the appropriate AIService based on environment configuration.

    If AI_PROVIDER=demo, always use the deterministic demo service.
    If GEMINI_API_KEY is set and non-empty, returns the real Gemini service.
    Otherwise, falls back to the deterministic demo service.
    """
    global _cached_service
    if _cached_service is not None:
        return _cached_service

    import os
    settings = get_settings()
    provider_override = os.environ.get("AI_PROVIDER", "").lower() or settings.AI_PROVIDER.lower()

    if provider_override == "demo":
        from app.ai.demo_service import DemoAIService
        _cached_service = DemoAIService()
    elif settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
        from app.ai.gemini_service import GeminiAIService
        _cached_service = GeminiAIService()
    else:
        from app.ai.demo_service import DemoAIService
        _cached_service = DemoAIService()

    return _cached_service
