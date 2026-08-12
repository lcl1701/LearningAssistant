"""End-to-end pipeline test: fetch -> clean -> LLM summarize."""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from loguru import logger
logger.remove()  # silence loguru for cleaner output

async def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.ruanyifeng.com/blog/2024/01/weekly-issue-287.html"

    print("=" * 60)
    print(" FULL PIPELINE TEST")
    print("=" * 60)
    print(f" URL: {url}\n")

    # Step 1: Fetch & Clean
    print("Step 1: Fetching and cleaning content...")
    from src.services.content_cleaner import ContentCleaner
    cleaner = ContentCleaner()
    cleaned = await cleaner.clean_from_url(url)
    print(f"   Title: {cleaned.title}")
    print(f"   Words: {cleaned.word_count}")
    print(f"   Source: {cleaned.original_url}\n")

    # Step 2: LLM Summary
    print("Step 2: Generating LLM summary (this may take 10-30s)...")
    from src.services.llm_service import LLMService
    llm = LLMService()
    output = await llm.generate_summary(cleaned.cleaned_content, title=cleaned.title)

    print(f"\n=== SUMMARY ===")
    print(f"{output.summary[:500]}")

    print(f"\n=== KEY POINTS ({len(output.key_points)}) ===")
    for i, kp in enumerate(output.key_points, 1):
        print(f"  {i}. {kp[:100]}")

    print(f"\n=== TAGS ===")
    print(f"  {', '.join(output.tags)}")

    if output.action_items:
        print(f"\n=== ACTION ITEMS ({len(output.action_items)}) ===")
        for i, item in enumerate(output.action_items, 1):
            print(f"  [{i}] {item[:100]}")

    if output.golden_quotes:
        print(f"\n=== GOLDEN QUOTES ===")
        for q in output.golden_quotes:
            print(f"  > {q[:100]}")

    if output.markmap_markdown:
        print(f"\n=== MARKMAP (mind map structure) ===")
        print(f"  {output.markmap_markdown[:300]}")

    print(f"\n{'=' * 60}")
    print(f" Pipeline test {'PASSED' if output.summary else 'FAILED'}")

if __name__ == "__main__":
    asyncio.run(main())
