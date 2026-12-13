"""Ensure priority research links remain first on independent research divisions."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "docs/network/research-center"
SLUGS = ["collaboration","experimental-systems","frontier-roadmap","open-source","publications","research-workforce","technical-advances"]

class NavLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_nav = False
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "nav" and attrs.get("aria-label") == "Research navigation":
            self.in_nav = True
        if tag == "a" and self.in_nav:
            self.links.append(attrs.get("href"))
    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_nav = False

class ResearchPriorityNavigationTests(unittest.TestCase):
    def test_priority_links(self):
        for slug in SLUGS:
            with self.subTest(slug=slug):
                page = ROOT / slug / "index.html"
                parser = NavLinks()
                parser.feed(page.read_text(encoding="utf-8"))
                self.assertEqual(parser.links[:4], [
                    "../../../", "../global-ai-missions/",
                    "../automated-ai-researcher/", "../"])
                self.assertEqual(len(parser.links), len(set(parser.links)))
                for href in parser.links:
                    self.assertTrue((page.parent / href / "index.html").is_file(), href)
