import json
from typing import Optional
from app.config import get_settings


async def call_llm(
    system_prompt: str,
    user_message: str,
    temperature: float = 0.3,
    json_mode: bool = True,
) -> dict | str:
    """Call LLM with provider abstraction. Returns parsed JSON if json_mode=True."""
    settings = get_settings()

    if settings.AI_PROVIDER == "openai":
        return await _call_openai(settings, system_prompt, user_message, temperature, json_mode)
    elif settings.AI_PROVIDER == "anthropic":
        return await _call_anthropic(settings, system_prompt, user_message, temperature, json_mode)
    else:
        raise ValueError(f"Unknown AI provider: {settings.AI_PROVIDER}")


async def _call_openai(settings, system_prompt: str, user_message: str, temperature: float, json_mode: bool) -> dict | str:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    kwargs = {
        "model": settings.AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    response = await client.chat.completions.create(**kwargs)
    content = response.choices[0].message.content

    if json_mode:
        return json.loads(content)
    return content


async def _call_anthropic(settings, system_prompt: str, user_message: str, temperature: float, json_mode: bool) -> dict | str:
    import anthropic

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    suffix = "\n\nReturn your response as valid JSON only." if json_mode else ""
    response = await client.messages.create(
        model=settings.AI_MODEL,
        max_tokens=4096,
        system=system_prompt + suffix,
        messages=[{"role": "user", "content": user_message}],
        temperature=temperature,
    )
    content = response.content[0].text

    if json_mode:
        # Strip markdown code fences if present
        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(lines[1:-1])
        return json.loads(content)
    return content
