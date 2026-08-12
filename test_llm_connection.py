"""LLM connection test script — tests aggregated API connectivity."""

import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from src.config.settings import settings


async def main():
    print("=" * 50)
    print(" LLM Connection Test")
    print("=" * 50)

    # 1. Check config
    print(f"\n Current config:")
    print(f"   OpenAI API Key:     {'SET' if settings.openai_api_key else 'NOT SET'}")
    print(f"   OpenAI Base URL:    {settings.openai_base_url}")
    print(f"   Anthropic API Key:  {'SET' if settings.anthropic_api_key else 'NOT SET'}")
    print(f"   Anthropic Base URL: {settings.anthropic_base_url or '(not set)'}")
    print(f"   Summary model:      {settings.llm_summary_model}")
    print(f"   Cheap model:        {settings.llm_cheap_model}")

    if not settings.openai_api_key and not settings.anthropic_api_key:
        print("\n ERROR: No API Key configured!")
        print("\nPlease edit .env and set either:")
        print("  1. OPENAI_API_KEY + OPENAI_BASE_URL")
        print("  2. ANTHROPIC_API_KEY + ANTHROPIC_BASE_URL")
        return

    # 2. Select protocol
    if settings.anthropic_api_key:
        protocol = "Anthropic"
        from anthropic import AsyncAnthropic
        kwargs = {"api_key": settings.anthropic_api_key}
        if settings.anthropic_base_url:
            kwargs["base_url"] = settings.anthropic_base_url
        client = AsyncAnthropic(**kwargs)
    else:
        protocol = "OpenAI"
        from openai import AsyncOpenAI
        client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )

    print(f"\n Using protocol: {protocol}")
    print(f" Testing API connection...\n")

    # 3. Send test request
    try:
        if protocol == "Anthropic":
            response = await client.messages.create(
                model=settings.llm_summary_model,
                max_tokens=256,
                messages=[{"role": "user", "content": "Say hello in one word."}],
            )
            reply = response.content[0].text if response.content else ""
        else:
            response = await client.chat.completions.create(
                model=settings.llm_summary_model,
                messages=[{"role": "user", "content": "Say hello in one word."}],
                max_tokens=256,
            )
            reply = response.choices[0].message.content or ""

        print(f" API connection successful!")
        print(f"   Model reply: {reply.strip()}")
        print(f"\n Config is correct! Ready for full pipeline test.")

    except Exception as e:
        print(f" API connection failed!")
        print(f"   Error: {str(e)}")
        print(f"\n Possible issues:")
        print(f"  1. API Key is incorrect")
        print(f"  2. Base URL is wrong (check /v1 suffix)")
        print(f"  3. Model '{settings.llm_summary_model}' not available on this API")
        print(f"  4. Network issue (proxy needed?)")


if __name__ == "__main__":
    asyncio.run(main())
