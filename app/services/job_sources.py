"""Adapters for external job-listing providers."""

import json
import re
import time
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from flask import current_app


class JobProviderNotConfigured(Exception):
    """Raised when the provider credentials are not configured."""


class JobProviderError(Exception):
    """Raised when the provider cannot return usable job data."""


_REMOTIVE_CACHE_TTL = 6 * 60 * 60
_REMOTIVE_CACHE_LOCK = Lock()


def _text(value):
    if not isinstance(value, str):
        return ""
    value = re.sub(r"\*\*(.*?)\*\*", r"\1", value)
    return " ".join(value.split())


def _external_link(value):
    if not isinstance(value, str):
        return ""
    parsed = urlparse(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return value.strip()


def _salary_range(item):
    minimum = item.get("salary_min")
    maximum = item.get("salary_max")
    if not isinstance(minimum, (int, float)) or isinstance(minimum, bool):
        minimum = None
    if not isinstance(maximum, (int, float)) or isinstance(maximum, bool):
        maximum = None
    if minimum is not None and maximum is not None:
        return f"{minimum:,.0f}–{maximum:,.0f}"
    if minimum is not None:
        return f"From {minimum:,.0f}"
    if maximum is not None:
        return f"Up to {maximum:,.0f}"
    return ""


def _normalise_job(item):
    if not isinstance(item, dict):
        return None
    title = _text(item.get("title"))
    if not title:
        return None
    company = item.get("company")
    location = item.get("location")
    return {
        "id": _text(item.get("id")),
        "title": title,
        "company": _text(company.get("display_name")) if isinstance(company, dict) else "",
        "location": _text(location.get("display_name")) if isinstance(location, dict) else "",
        "description": _text(item.get("description")),
        "salary_range": _salary_range(item),
        "contract_type": _text(item.get("contract_type")),
        "created": _text(item.get("created")),
        "url": _external_link(item.get("redirect_url")),
        "source": "Adzuna",
    }


def _normalise_remotive_job(item):
    if not isinstance(item, dict):
        return None
    title = _text(item.get("title"))
    if not title:
        return None
    description = item.get("description")
    if isinstance(description, str):
        description = re.sub(r"<[^>]*>", " ", description)
        description = re.sub(r"\s+([.,;:!?])", r"\1", description)
    return {
        "id": _text(str(item.get("id", ""))),
        "title": title,
        "company": _text(item.get("company_name")),
        "location": _text(item.get("candidate_required_location")),
        "description": _text(description)[:5000],
        "salary_range": _text(item.get("salary")),
        "contract_type": _text(item.get("job_type")),
        "created": _text(item.get("publication_date")),
        "url": _external_link(item.get("url")),
        "source": "Remotive",
    }


def search_adzuna_jobs(query="", skill="", experience="", limit=10):
    """Search Adzuna and return display-safe listings without persisting them."""
    app_id = current_app.config.get("ADZUNA_APP_ID", "").strip()
    app_key = current_app.config.get("ADZUNA_APP_KEY", "").strip()
    if not app_id or not app_key:
        raise JobProviderNotConfigured

    country = current_app.config.get("ADZUNA_COUNTRY", "in").strip().lower()
    if not re.fullmatch(r"[a-z]{2}", country):
        current_app.logger.error("ADZUNA_COUNTRY must be a two-letter country code.")
        raise JobProviderError

    terms = [part.strip() for part in (query, skill, experience) if part and part.strip()]
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": min(max(int(limit), 1), 20),
        "content-type": "application/json",
    }
    if terms:
        params["what"] = " ".join(terms)[:200]
    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1?{urlencode(params)}"
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "PathwayPlacementPortal/1.0"})
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        current_app.logger.warning("Adzuna returned HTTP %s.", error.code)
        raise JobProviderError from error
    except URLError as error:
        current_app.logger.warning("Adzuna request failed (%s).", type(error.reason).__name__)
        raise JobProviderError from error
    except (TimeoutError, OSError) as error:
        current_app.logger.warning("Adzuna request failed (%s).", type(error).__name__)
        raise JobProviderError from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        current_app.logger.warning("Adzuna returned invalid JSON (%s).", type(error).__name__)
        raise JobProviderError from error

    rows = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        current_app.logger.warning("Adzuna response did not contain a results list.")
        raise JobProviderError
    jobs = [_normalise_job(item) for item in rows]
    jobs = [job for job in jobs if job]
    if len(jobs) != len(rows):
        current_app.logger.warning("Skipped %s malformed Adzuna listings.", len(rows) - len(jobs))
    return jobs


def search_remotive_jobs(query="", skill="", experience="", limit=10, internship_only=False):
    """Search the public Remotive feed without credentials, caching one feed for six hours."""
    cache = current_app.extensions.setdefault(
        "remotive_jobs_cache",
        {"fetched_at": None, "jobs": [], "error": False},
    )
    with _REMOTIVE_CACHE_LOCK:
        now = time.monotonic()
        fetched_at = cache["fetched_at"]
        if fetched_at is None or now - fetched_at >= _REMOTIVE_CACHE_TTL:
            request = Request(
                "https://remotive.com/api/remote-jobs",
                headers={
                    "Accept": "application/json",
                    "User-Agent": "PathwayPlacementPortal/1.0",
                },
            )
            try:
                with urlopen(request, timeout=8) as response:
                    payload = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                current_app.logger.warning("Remotive returned HTTP %s.", error.code)
                cache.update(fetched_at=time.monotonic(), jobs=[], error=True)
                raise JobProviderError from error
            except URLError as error:
                current_app.logger.warning("Remotive request failed (%s).", type(error.reason).__name__)
                cache.update(fetched_at=time.monotonic(), jobs=[], error=True)
                raise JobProviderError from error
            except (TimeoutError, OSError) as error:
                current_app.logger.warning("Remotive request failed (%s).", type(error).__name__)
                cache.update(fetched_at=time.monotonic(), jobs=[], error=True)
                raise JobProviderError from error
            except (json.JSONDecodeError, UnicodeDecodeError) as error:
                current_app.logger.warning("Remotive returned invalid JSON (%s).", type(error).__name__)
                cache.update(fetched_at=time.monotonic(), jobs=[], error=True)
                raise JobProviderError from error

            rows = payload.get("jobs") if isinstance(payload, dict) else None
            if not isinstance(rows, list):
                current_app.logger.warning("Remotive response did not contain a jobs list.")
                cache.update(fetched_at=time.monotonic(), jobs=[], error=True)
                raise JobProviderError
            jobs = [_normalise_remotive_job(item) for item in rows]
            jobs = [job for job in jobs if job]
            if len(jobs) != len(rows):
                current_app.logger.warning("Skipped %s malformed Remotive listings.", len(rows) - len(jobs))
            cache.update(fetched_at=time.monotonic(), jobs=jobs, error=False)

        if cache["error"]:
            raise JobProviderError
        jobs = list(cache["jobs"])

    terms = [part.strip().casefold() for part in (query, skill, experience) if part and part.strip()]
    if internship_only:
        jobs = [
            job for job in jobs
            if job["contract_type"].casefold() == "internship"
            or (not job["contract_type"] and "intern" in job["title"].casefold())
        ]
    if terms:
        filtered_jobs = []
        for job in jobs:
            searchable = " ".join(
                job.get(field, "")
                for field in ("title", "company", "location", "description", "salary_range", "contract_type")
            ).casefold()
            if all(term in searchable for term in terms):
                filtered_jobs.append(job)
        jobs = filtered_jobs
    return jobs[:min(max(int(limit), 1), 20)]
