#!/usr/bin/env python3
"""URL selection and the browser fallback decision. No network."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_policies import (is_challenge, is_reorder_noise, load_config,
                            merge_index_urls, needs_render)


def test_index_urls_are_not_dropped():
    cited = {"https://example.com/cited": ["acme"]}
    index = {
        "https://example.com/cited": {"last_checked": "2026-10-25", "vendors": ["acme"]},
        "https://trust.mistral.ai/": {"last_attempt": "2026-10-21",
                                      "last_error": "only 0 chars of text (likely JavaScript-rendered)"},
        "https://x.ai/security": {"last_checked": "2026-10-21", "vendors": ["xai"], "last_error": None},
    }
    merged = merge_index_urls(dict(cited), index)
    assert set(merged) == set(index)
    assert merged["https://example.com/cited"] == ["acme"]
    assert merged["https://x.ai/security"] == ["xai"]
    assert merged["https://trust.mistral.ai/"] == []


def test_needs_render_covers_empty_shell_and_bot_wall():
    assert needs_render(200, 0)
    assert needs_render(200, 199)
    assert not needs_render(200, 200)
    assert needs_render(403, 5000)
    assert needs_render(401, 0)
    assert not needs_render(404, 0)
    assert not needs_render(500, 0)


def test_challenge_page_is_not_a_document():
    assert is_challenge("Attention Required! | Cloudflare\nPlease enable cookies")
    assert is_challenge("Just a moment...\nChecking your browser")
    assert not is_challenge("Security at Mistral AI\nWelcome to Mistral Trust Center")


def test_reordered_block_is_ignored_only_for_listed_url():
    cfg = {"ignore_reorder_urls": ["https://cohere.com/data-usage-policy"]}
    block = [
        "Enterprise Data Commitments",
        "Data Handling and Retention",
        "We automatically delete logged prompts and generations after 30 days.",
        "Privacy and Security Compliance",
    ]
    faq = [
        "Enterprise Data Commitments FAQ",
        "What is Cohere’s approach to privacy compliance?",
    ]
    prev = "\n".join(["Last Update: December 5, 2025", *block, *faq])
    cur = "\n".join(["Last Update: December 5, 2025", *faq, *block])
    url = "https://cohere.com/data-usage-policy"
    assert is_reorder_noise(url, prev, cur, cfg)
    assert not is_reorder_noise("https://example.com/policy", prev, cur, cfg)
    assert not is_reorder_noise(url, prev, cur.replace("30 days", "60 days"), cfg)
    assert not is_reorder_noise(url, prev, prev, cfg)
    assert url in load_config()["ignore_reorder_urls"]


if __name__ == "__main__":
    test_index_urls_are_not_dropped()
    test_needs_render_covers_empty_shell_and_bot_wall()
    test_challenge_page_is_not_a_document()
    test_reordered_block_is_ignored_only_for_listed_url()
    print("ok")
