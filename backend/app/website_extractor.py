"""
Fetches a company website and pulls out the readable text (title, meta
description, headings, paragraph copy) to hand to Claude as context for
AI Assist's suggestions.

This is a plain HTTP GET + HTML parse -- it does not run JavaScript, so
sites that render their content client-side (many single-page apps) may
come back mostly empty. That's a real limitation worth knowing about
rather than a bug to chase: pointing AI Assist at a static marketing page
or an "About" page works best.
"""
import re

import requests
from bs4 import BeautifulSoup

MAX_CHARS = 8000
FETCH_TIMEOUT = 10
USER_AGENT = (
    "Mozilla/5.0 (compatible; BrandGuideGeneratorBot/1.0; "
    "+https://envis8ge.com) AI-assist website fetcher"
)


class WebsiteFetchError(Exception):
    pass


def fetch_website_text(url: str) -> dict:
    if not re.match(r"^https?://", url.strip(), re.IGNORECASE):
        url = f"https://{url.strip()}"

    try:
        resp = requests.get(
            url,
            timeout=FETCH_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
            allow_redirects=True,
        )
        resp.raise_for_status()
    except requests.exceptions.RequestException as e:
        raise WebsiteFetchError(f"Couldn't reach {url}: {e}") from e

    content_type = resp.headers.get("content-type", "")
    if "html" not in content_type.lower():
        raise WebsiteFetchError(f"{url} didn't return an HTML page (got {content_type or 'unknown content type'})")

    soup = BeautifulSoup(resp.text, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else ""

    meta_description = ""
    meta_tag = soup.find("meta", attrs={"name": "description"}) or soup.find(
        "meta", attrs={"property": "og:description"}
    )
    if meta_tag and meta_tag.get("content"):
        meta_description = meta_tag["content"].strip()

    headings = [
        h.get_text(" ", strip=True)
        for h in soup.find_all(["h1", "h2", "h3"])
        if h.get_text(strip=True)
    ]

    body_text = soup.get_text(" ", strip=True)
    body_text = re.sub(r"\s+", " ", body_text).strip()

    combined = "\n".join(
        filter(
            None,
            [
                f"Page title: {title}" if title else "",
                f"Meta description: {meta_description}" if meta_description else "",
                ("Headings: " + " | ".join(headings[:20])) if headings else "",
                f"Page text: {body_text}",
            ],
        )
    )[:MAX_CHARS]

    if len(combined.strip()) < 50:
        raise WebsiteFetchError(
            f"Found almost no readable text on {url} -- it may be a JavaScript-rendered "
            "site that this fetcher can't see. Try a static page like an About page."
        )

    return {"url": url, "title": title, "text": combined}
