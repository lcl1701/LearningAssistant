"""Tests for URL extraction in routes module."""

import pytest

from src.api.routes import _extract_urls, _extract_share_url


class TestExtractShareUrl:
    """Tests for extracting links from Feishu share cards."""

    def test_share_chat_with_weixin_url(self):
        content = '{"content": "https://mp.weixin.qq.com/s/abc123", "share_type": "share_chat"}'
        assert _extract_share_url(content, "share_chat") == "https://mp.weixin.qq.com/s/abc123"

    def test_share_user_with_zhihu_url(self):
        content = '{"type": "share_user", "url": "https://zhuanlan.zhihu.com/p/123"}'
        assert _extract_share_url(content, "share_user") == "https://zhuanlan.zhihu.com/p/123"

    def test_skips_feishu_internal_link(self):
        content = '{"url": "https://bytedance.feishu.cn/docx/dqxyz"}'
        assert _extract_share_url(content, "share_chat") == ""

    def test_share_with_csdn_url(self):
        content = '{"link": "https://blog.csdn.net/user/a/123"}'
        assert _extract_share_url(content, "share_user") == "https://blog.csdn.net/user/a/123"

    def test_no_url_returns_empty(self):
        assert _extract_share_url("{}", "share_chat") == ""
        assert _extract_share_url("not json", "share_chat") == ""


class TestExtractUrls:
    """Tests for URL extraction helper."""

    def test_single_url(self):
        text = "Check this out: https://www.example.com/article"
        urls = _extract_urls(text)
        assert len(urls) == 1
        assert "https://www.example.com/article" in urls[0]

    def test_multiple_urls(self):
        text = "See https://example.com and https://blog.test.org/post/123"
        urls = _extract_urls(text)
        assert len(urls) == 2

    def test_no_url(self):
        text = "Just plain text with no URLs"
        urls = _extract_urls(text)
        assert urls == []

    def test_zhihu_url(self):
        text = "https://zhuanlan.zhihu.com/p/123456789"
        urls = _extract_urls(text)
        assert len(urls) == 1
        assert "zhuanlan.zhihu.com" in urls[0]

    def test_csdn_url(self):
        text = "https://blog.csdn.net/username/article/details/123456789"
        urls = _extract_urls(text)
        assert len(urls) == 1
        assert "csdn.net" in urls[0]

    def test_weixin_url(self):
        text = "https://mp.weixin.qq.com/s/abcdefg123456"
        urls = _extract_urls(text)
        assert len(urls) == 1
        assert "weixin.qq.com" in urls[0]

    def test_http_url(self):
        text = "http://example.com/simple"
        urls = _extract_urls(text)
        assert len(urls) == 1

    def test_url_with_query_params(self):
        text = "https://example.com/search?q=test&page=1&sort=date"
        urls = _extract_urls(text)
        assert len(urls) == 1
        assert "q=test" in urls[0]
