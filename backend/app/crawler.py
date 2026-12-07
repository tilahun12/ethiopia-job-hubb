"""Permitted RSS/Atom and JSON-feed ingestion. Add source-specific adapters only with authorization."""
from datetime import datetime, timezone
from urllib.parse import urlparse
import feedparser, httpx, hashlib
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from .models import Job, CrawlerSource, CrawlerLog
from .config import settings

def _clean(html):
    return BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True)

def _source_key(url):
    return hashlib.sha256(url.encode()).hexdigest()[:24]

def run_source(db: Session, source: CrawlerSource) -> int:
    if not source.terms_confirmed:
        raise ValueError("Source terms/permission have not been confirmed")
    if not source.enabled:
        return 0
    headers = {"User-Agent": settings.crawler_user_agent}
    added = 0
    try:
        if source.source_type == "rss":
            feed = feedparser.parse(source.url)
            if feed.bozo and not feed.entries:
                raise ValueError("Could not parse RSS/Atom feed")
            for entry in feed.entries:
                link = entry.get("link", "")
                if not link:
                    continue
                source_id = entry.get("id") or link
                exists = db.query(Job).filter_by(source_key=_source_key(source.url), source_job_id=source_id).first()
                if exists:
                    continue
                title = _clean(entry.get("title", "Vacancy"))
                summary = _clean(entry.get("summary", "See original source for full details"))
                db.add(Job(title=title[:250], company=source.name[:200], location="Ethiopia",
                           description=summary or title, application_url=link, source_url=link,
                           source_name=source.name, source_key=_source_key(source.url),
                           source_job_id=source_id[:300], verification_status="unverified"))
                added += 1
        elif source.source_type == "json":
            with httpx.Client(timeout=20, headers=headers, follow_redirects=True) as client:
                response = client.get(source.url)
                response.raise_for_status()
                payload = response.json()
            items = payload if isinstance(payload, list) else payload.get("jobs", [])
            for item in items:
                link = item.get("application_url") or item.get("url")
                title = item.get("title")
                if not link or not title:
                    continue
                sid = str(item.get("id") or link)
                if db.query(Job).filter_by(source_key=_source_key(source.url), source_job_id=sid).first():
                    continue
                db.add(Job(title=str(title)[:250], company=str(item.get("company") or source.name)[:200],
                           location=str(item.get("location") or "Ethiopia")[:160],
                           description=str(item.get("description") or title),
                           application_url=link, source_url=link, source_name=source.name,
                           source_key=_source_key(source.url), source_job_id=sid[:300],
                           category=item.get("category"), skills=str(item.get("skills") or ""),
                           verification_status="unverified"))
                added += 1
        else:
            raise ValueError("Unsupported adapter. Use rss or json.")
        source.last_status = "success"
        source.last_error = None
        source.last_run_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.add(CrawlerLog(source_name=source.name, status="success", message="Source processed", jobs_added=added))
        db.commit()
        return added
    except Exception as exc:
        source.last_status = "error"
        source.last_error = str(exc)[:2000]
        source.last_run_at = datetime.utcnow()
        db.add(CrawlerLog(source_name=source.name, status="error", message=str(exc)[:2000], jobs_added=0))
        db.commit()
        raise
