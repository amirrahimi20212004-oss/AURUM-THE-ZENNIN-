"""Bounded, robots.txt-respecting audit crawler for Trading Strategy
Guides (directive §4).

It inventories; it does not decide. Every page gets a *provisional*
content classification from simple structural cues, and a human reviews
the inventory before any article becomes a catalogue entry — nothing is
auto-promoted to executable.

Copyright: the inventory stores URL, title, headings, a content hash and
the provisional classification. Page bodies are only cached locally
(under the caller's cache directory, which is git-ignored) for the
owner's own review, never written into the repository.

The network is injected (`fetch`), so the crawler is fully testable
offline and the build session, whose network policy blocks the site,
can still verify the logic.
"""

from __future__ import annotations

import hashlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser

USER_AGENT = "AurumResearchAudit/1.0 (+personal research inventory; low rate)"


@dataclass(frozen=True, slots=True)
class FetchResult:
    url: str
    status: int
    body: str


Fetch = Callable[[str], FetchResult]


def urllib_fetch(url: str, *, timeout: float = 30.0) -> FetchResult:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return FetchResult(
                url, response.status, response.read().decode(charset, "replace")
            )
    except urllib.error.HTTPError as exc:
        return FetchResult(url, exc.code, "")
    except OSError as exc:
        return FetchResult(url, 0, f"transport error: {exc}")


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.headings: list[str] = []
        self.links: list[str] = []
        self.text_chunks: list[str] = []
        self._stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._stack.append(tag)
        if tag == "a":
            for key, value in attrs:
                if key == "href" and value:
                    self.links.append(value)

    def handle_endtag(self, tag: str) -> None:
        while self._stack:
            if self._stack.pop() == tag:
                break

    def handle_data(self, data: str) -> None:
        if not self._stack:
            return
        current = self._stack[-1]
        text = data.strip()
        if not text:
            return
        if current == "title":
            self.title += text
        elif current in ("h1", "h2", "h3"):
            self.headings.append(text)
        if current not in ("script", "style"):
            self.text_chunks.append(text)


_RULE_CUES = (
    "entry",
    "stop loss",
    "stop-loss",
    "take profit",
    "exit",
    "step 1",
    "step #1",
    "buy",
    "sell",
    "rules",
)
_INDICATOR_CUES = ("what is the", "how to calculate", "formula", "indicator explained")
_MARKETING_CUES = (
    "sign up",
    "join now",
    "course",
    "membership",
    "subscribe",
    "discount",
)


def classify_page(title: str, headings: list[str], text: str) -> tuple[str, str]:
    """Provisional directive-§4 class plus the cue that decided it. A
    keyword heuristic, labelled as such; a human confirms every entry."""
    lowered = " ".join([title, *headings]).lower()
    body = text.lower()
    rule_hits = sum(cue in body for cue in _RULE_CUES)
    has_stop = "stop loss" in body or "stop-loss" in body
    has_exit = "take profit" in body or "exit" in body
    if "strategy" in lowered and rule_hits >= 5 and has_stop and has_exit:
        return (
            "complete_strategy",
            f"strategy title, {rule_hits} rule cues, stop and exit present",
        )
    if "strategy" in lowered and rule_hits >= 3:
        return (
            "partial_setup",
            f"strategy title, {rule_hits} rule cues, incomplete exits/stops",
        )
    if any(cue in lowered for cue in _INDICATOR_CUES) or "indicator" in lowered:
        return "indicator_explanation", "indicator wording in title/headings"
    if sum(cue in body for cue in _MARKETING_CUES) >= 3:
        return "marketing_content", "repeated promotional wording"
    if rule_hits >= 1:
        return (
            "educational_article",
            f"{rule_hits} rule cue(s) without a strategy frame",
        )
    return "general_concept", "no rule cues"


@dataclass(slots=True)
class PageRecord:
    url: str
    status: int
    title: str
    headings: list[str]
    content_sha256: str
    provisional_class: str
    classification_reason: str
    discovered_from: str | None


@dataclass(slots=True)
class CrawlReport:
    site: str
    robots_url: str
    robots_status: int
    allowed_by_robots: bool
    pages: list[PageRecord] = field(default_factory=list)
    inaccessible: list[dict[str, object]] = field(default_factory=list)
    disallowed_by_robots: list[str] = field(default_factory=list)
    skipped_off_domain: int = 0
    stopped_reason: str = ""

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


_ARCHIVE_HINTS = ("/category/", "/page/", "/blog", "/strategies", "/tag/", "/archive")
_EXCLUDE = re.compile(
    r"(\.(jpg|jpeg|png|gif|webp|svg|pdf|zip|css|js)$)|(/wp-(admin|login|json|content)/)"
    r"|(/feed/?$)|(\?replytocom=)|(#)"
)


def _normalise(base: str, href: str) -> str | None:
    url = urllib.parse.urljoin(base, href.strip())
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return None
    clean = urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc.lower(), parts.path, "", "")
    )
    return clean if not _EXCLUDE.search(url) else None


def crawl(
    site: str,
    *,
    fetch: Fetch,
    max_pages: int = 400,
    min_delay_seconds: float = 3.0,
    sleep: Callable[[float], None] = time.sleep,
    seeds: tuple[str, ...] = (),
) -> CrawlReport:
    """Breadth-first, on-domain, robots.txt-gated crawl.

    Fails closed: if robots.txt cannot be fetched (status 0 or 5xx), the
    crawl does not proceed — an unreadable robots file is not
    permission. A 404 robots.txt is the standard "no restrictions"
    signal and is honoured as such.
    """
    root = site if site.endswith("/") else site + "/"
    netloc = urllib.parse.urlsplit(root).netloc.lower()
    robots_url = urllib.parse.urljoin(root, "/robots.txt")
    robots = fetch(robots_url)
    report = CrawlReport(
        site=root,
        robots_url=robots_url,
        robots_status=robots.status,
        allowed_by_robots=False,
    )
    if robots.status == 0 or robots.status >= 500:
        report.stopped_reason = (
            f"robots.txt unreadable (status {robots.status}); not crawling"
        )
        report.inaccessible.append({"url": robots_url, "status": robots.status})
        return report
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(robots.body.splitlines() if robots.status == 200 else [])
    report.allowed_by_robots = parser.can_fetch(USER_AGENT, root)
    if not report.allowed_by_robots:
        report.stopped_reason = "robots.txt disallows the site root for this agent"
        return report
    delay = max(min_delay_seconds, float(parser.crawl_delay(USER_AGENT) or 0.0))

    queue: list[tuple[str, str | None]] = [(root, None), *[(s, None) for s in seeds]]
    seen: set[str] = set()
    fetched = 0
    while queue and fetched < max_pages:
        url, parent = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if urllib.parse.urlsplit(url).netloc.lower() != netloc:
            report.skipped_off_domain += 1
            continue
        if not parser.can_fetch(USER_AGENT, url):
            report.disallowed_by_robots.append(url)
            continue
        if fetched:
            sleep(delay)
        result = fetch(url)
        fetched += 1
        if result.status != 200:
            report.inaccessible.append({"url": url, "status": result.status})
            continue
        page = _PageParser()
        page.feed(result.body)
        text = " ".join(page.text_chunks)
        cls, reason = classify_page(page.title, page.headings, text)
        report.pages.append(
            PageRecord(
                url=url,
                status=result.status,
                title=page.title,
                headings=page.headings[:40],
                content_sha256=hashlib.sha256(result.body.encode("utf-8")).hexdigest(),
                provisional_class=cls,
                classification_reason=reason,
                discovered_from=parent,
            )
        )
        # Archive and category pages first, so pagination is covered
        # systematically before individual articles are exhausted.
        children = [c for c in (_normalise(url, h) for h in page.links) if c]
        children.sort(key=lambda c: (not any(h in c for h in _ARCHIVE_HINTS), c))
        queue.extend((c, url) for c in children if c not in seen)
    if not report.stopped_reason:
        report.stopped_reason = (
            "max_pages reached"
            if queue and fetched >= max_pages
            else "frontier exhausted"
        )
    return report


def match_candidates(
    report: CrawlReport, candidate_names: dict[str, str]
) -> dict[str, list[str]]:
    """Map each candidate id to inventory URLs whose title contains every
    significant word of the candidate name. A match is a lead for review,
    never a verification on its own."""
    out: dict[str, list[str]] = {}
    for sid, name in candidate_names.items():
        words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) > 2]
        out[sid] = [
            p.url for p in report.pages if all(w in p.title.lower() for w in words)
        ]
    return out
