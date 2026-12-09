# GOVIND AI LABS portfolio website

Static HTML/CSS with no external assets or application JavaScript. Public project information is derived from AgentForge-AI PORTFOLIO.md and PROFILE.md at commit 769b52c017461c8db3a6c6a6c01fd2148de80502. Links point to existing public project locations. The root project licenses do not imply third-party licensing or production certification. No private project source or data is included.

## Preview and test
Open docs/index.html in a browser, or run `python -m http.server 8000 --directory docs`. Run `python test_site.py` with Python 3.13.5, Playwright 1.57.0 and Chromium available at /usr/bin/chromium (adapt that path for other systems). The browser tests render the HTML offline with network requests blocked; the sitemap is fetched from a local Python HTTP server. Initial browser loopback navigation was blocked by the execution environment. No external link clicks, public hosting, search index status, formal accessibility audit or cross-browser compatibility were tested.

## GitHub Pages
The intended host is https://govind-singh999.github.io/AgentForge-AI/. Pages was disabled when checked. In AgentForge-AI Settings > Pages, select Deploy from a branch, main, /docs, then Save. Verify the deployment and HTTPS site before submitting sitemap.xml to a search engine. If the deployed URL differs, update canonical, Open Graph URL, JSON-LD URL and sitemap together. The sitemap includes the one public page; robots.txt belongs at host root, so none is included here. No search rankings or indexing are guaranteed.
