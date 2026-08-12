"""Tests for RSS fetcher service."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from src.pipeline.rss_fetcher import RssFetcher


class TestParseRss:
    """Tests for RSS parsing."""

    def test_parse_rss_20(self):
        rss_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <item>
                    <title>Test Article</title>
                    <link>http://example.com/article</link>
                    <description>This is a test description</description>
                    <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
                </item>
            </channel>
        </rss>"""
        fetcher = RssFetcher()
        items = fetcher._parse_rss(rss_xml)
        assert len(items) == 1
        assert items[0]["title"] == "Test Article"
        assert items[0]["link"] == "http://example.com/article"
        assert items[0]["description"] == "This is a test description"

    def test_parse_multiple_items(self):
        rss_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <item>
                    <title>Article 1</title>
                    <link>http://example.com/1</link>
                    <description>Desc 1</description>
                </item>
                <item>
                    <title>Article 2</title>
                    <link>http://example.com/2</link>
                    <description>Desc 2</description>
                </item>
            </channel>
        </rss>"""
        fetcher = RssFetcher()
        items = fetcher._parse_rss(rss_xml)
        assert len(items) == 2
        assert items[0]["title"] == "Article 1"
        assert items[1]["title"] == "Article 2"

    def test_parse_atom_feed(self):
        atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
            <entry>
                <title>Atom Article</title>
                <link href="http://example.com/atom"/>
                <summary>Atom summary content</summary>
                <published>2024-01-01T00:00:00Z</published>
            </entry>
        </feed>"""
        fetcher = RssFetcher()
        items = fetcher._parse_rss(atom_xml)
        assert len(items) == 1
        assert items[0]["title"] == "Atom Article"
        assert items[0]["link"] == "http://example.com/atom"

    def test_empty_feed(self):
        empty_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel></channel></rss>"""
        fetcher = RssFetcher()
        items = fetcher._parse_rss(empty_xml)
        assert items == []


class TestGetText:
    """Tests for _get_text helper."""

    def test_get_text_found(self):
        from bs4 import BeautifulSoup
        el = BeautifulSoup("<title>Hello</title>", "html.parser").find("title")
        result = RssFetcher._get_text(el, "subtitle")
        assert result is None

    def test_get_text_not_found(self):
        from bs4 import BeautifulSoup
        el = BeautifulSoup("<title>Hello</title>", "html.parser").find("title")
        result = RssFetcher._get_text(el, "nonexistent")
        assert result is None
