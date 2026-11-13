#!/usr/bin/env python3
"""
search_specs.py — Web search + cache for real part specifications.

CRITICAL: Never fabricate dimensions. This script enforces the "search first" rule
by fetching real specs from the web and caching them locally to avoid redundant searches.

Search strategy (three-tier fallback):
  1. DuckDuckGo Instant Answer API — fast, no key, works for common parts
  2. HTML fetch fallback — fetches candidate URLs and extracts numbers with regex
     when DDG returns no concrete millimeter values
  3. If both fail: emits a structured "not_found" result with suggested URLs
     so the AI can use its own search_web / WebFetch tools, or the Bright Data
     MCP server, to finish the job. A page the AI fetched that way can be fed back
     with --page so its numbers are extracted and cached like any other result.

Usage:
    python3 search_specs.py "Canon EF 40mm f2.8 lens outer diameter"
    python3 search_specs.py "M3 hex nut width across flats"
    python3 search_specs.py "Raspberry Pi 4 board dimensions"
    python3 search_specs.py --url https://... "Canon EF 40mm specs"  # fetch a specific page
    python3 search_specs.py --page saved.md --url https://... "query"  # cache a page saved from Bright Data
    python3 search_specs.py --list                    # show cached entries
    python3 search_specs.py --clear                   # clear cache
    python3 search_specs.py "query" --json            # JSON output for scripting

Cache file: specs_cache.json (in the same directory as this script)
"""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

try:
    import requests
except ImportError:
    print("ERROR: Missing dependency. Run: pip install requests")
    sys.exit(1)

# Regex to extract numeric measurements from HTML/text.
# Matches patterns like: 67.5mm, 67.5 mm, 2.658", 2.658 inches, ∅67.5
_MM_PATTERN = re.compile(
    r'(\d+(?:\.\d+)?)\s*(?:mm|millimeter|millimetre)',
    re.IGNORECASE,
)
_INCH_PATTERN = re.compile(
    r'(\d+(?:\.\d+)?)\s*(?:"|inch(?:es)?|in\b)',
    re.IGNORECASE,
)

CACHE_FILE = Path(__file__).parent.parent / "specs_cache.json"
CACHE_TTL_DAYS = 30  # re-search after 30 days


def load_cache() -> dict:
    if CACHE_FILE.exists():
        with open(CACHE_FILE) as f:
            return json.load(f)
    return {}


def save_cache(cache: dict) -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2)


def cache_key(query: str) -> str:
    return hashlib.sha256(query.lower().strip().encode()).hexdigest()[:16]


def is_cache_fresh(entry: dict) -> bool:
    cached_at = datetime.fromisoformat(entry["cached_at"])
    age_days = (datetime.now(timezone.utc) - cached_at).days
    return age_days < CACHE_TTL_DAYS


def _extract_measurements(text: str) -> dict:
    """Extract mm and inch measurements from raw text."""
    mm_values = [float(m) for m in _MM_PATTERN.findall(text)]
    inch_values = [float(m) for m in _INCH_PATTERN.findall(text)]
    # Convert inches to mm
    inch_as_mm = [round(v * 25.4, 2) for v in inch_values]
    all_mm = sorted(set(mm_values + inch_as_mm))
    # Filter to plausible FDM range: 0.1mm – 2000mm
    plausible = [v for v in all_mm if 0.1 <= v <= 2000]
    return {
        "mm_values": mm_values,
        "inch_values": inch_values,
        "all_mm_plausible": plausible,
    }


def fetch_url_specs(url: str, query: str) -> dict:
    """
    Fetch a URL and extract numeric measurements from the page text.
    Tier-2 fallback when DDG Instant Answer returns nothing useful.
    """
    print(f"  Fetching URL: {url}")
    headers = {"User-Agent": "Mozilla/5.0 (compatible; 3d-print-skill/0.3)"}
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        # Strip HTML tags with simple regex (no BeautifulSoup dep)
        text = re.sub(r'<[^>]+>', ' ', resp.text)
        text = re.sub(r'\s+', ' ', text)

        measurements = _extract_measurements(text)
        has_data = bool(measurements["all_mm_plausible"])

        return {
            "query": query,
            "source_url": url,
            "source": "direct_fetch",
            "measurements": measurements,
            "text_excerpt": text[:800],
            "searched_at": datetime.now(timezone.utc).isoformat(),
            "status": "fetched_with_data" if has_data else "fetched_no_measurements",
        }
    except requests.RequestException as e:
        return {
            "query": query,
            "source_url": url,
            "error": str(e),
            "status": "fetch_failed",
            "searched_at": datetime.now(timezone.utc).isoformat(),
        }


def page_specs(page: Path, query: str, url: Optional[str]) -> dict:
    """
    Extract measurements from a page the AI already fetched (e.g. Bright Data's
    scrape_as_markdown output saved to a file), so it is cached like a search result.
    """
    text = page.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r'\s+', ' ', text)
    measurements = _extract_measurements(text)
    return {
        "query": query,
        "source_url": url,
        "source": "saved_page",
        "measurements": measurements,
        "text_excerpt": text[:800],
        "searched_at": datetime.now(timezone.utc).isoformat(),
        "status": "fetched_with_data" if measurements["all_mm_plausible"] else "fetched_no_measurements",
    }


def search_ddg(query: str) -> dict:
    """Tier-1: DuckDuckGo Instant Answer API."""
    print(f"Searching DDG: {query}")
    try:
        url = "https://api.duckduckgo.com/"
        params = {
            "q": query,
            "format": "json",
            "no_redirect": "1",
            "no_html": "1",
            "skip_disambig": "1",
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        abstract = data.get("AbstractText", "").strip()
        source_url = data.get("AbstractURL", "")
        answer = data.get("Answer", "").strip()
        related = [r.get("Text", "") for r in data.get("RelatedTopics", [])[:3] if r.get("Text")]

        combined_text = " ".join(filter(None, [abstract, answer] + related))
        measurements = _extract_measurements(combined_text)
        has_concrete = bool(measurements["all_mm_plausible"])

        return {
            "query": query,
            "answer": answer or None,
            "abstract": abstract or None,
            "source": data.get("AbstractSource") or "DuckDuckGo",
            "source_url": source_url or None,
            "related": related,
            "measurements": measurements,
            "searched_at": datetime.now(timezone.utc).isoformat(),
            "status": "found" if has_concrete else (
                "found_no_measurements" if (abstract or answer) else "no_instant_answer"
            ),
        }
    except requests.RequestException as e:
        return {
            "query": query,
            "error": str(e),
            "status": "search_failed",
            "searched_at": datetime.now(timezone.utc).isoformat(),
        }


def search_web(query: str, fetch_url: Optional[str] = None) -> dict:
    """
    Three-tier search strategy:
      1. DDG Instant Answer
      2. HTML fetch of a specific URL (if --url provided, or DDG returns a source_url)
      3. Emit not_found with suggested next steps for the AI

    Returns a result dict with 'status' indicating what was found.
    Status values:
      found                — DDG returned text with concrete mm values
      found_no_measurements — DDG returned text but no mm numbers extracted
      fetched_with_data    — URL fetch returned mm values
      fetched_no_measurements — URL fetched but no numbers found
      not_found            — all tiers exhausted; AI should use search_web tool
      search_failed        — network error
    """
    # If a specific URL was provided, go straight to fetch
    if fetch_url:
        return fetch_url_specs(fetch_url, query)

    # Tier 1: DDG
    result = search_ddg(query)

    # If DDG found concrete measurements, we're done
    if result.get("measurements", {}).get("all_mm_plausible"):
        return result

    # Tier 2: if DDG returned a source URL, fetch it for deeper extraction
    if result.get("source_url") and result["status"] not in ("search_failed",):
        print(f"  DDG returned no measurements — fetching source URL...")
        fetch_result = fetch_url_specs(result["source_url"], query)
        if fetch_result.get("measurements", {}).get("all_mm_plausible"):
            # Merge DDG context into fetch result
            fetch_result["ddg_abstract"] = result.get("abstract")
            return fetch_result

    # Tier 3: not found — give AI actionable next steps
    if result["status"] in ("no_instant_answer", "found_no_measurements"):
        print(f"  No measurements found in DDG or source page.")
        print(f"  ACTION REQUIRED: Use search_web tool or WebFetch on a datasheet URL.")
        result["status"] = "not_found"
        result["ai_next_steps"] = (
            f"search_specs.py could not find concrete millimeter values for: '{query}'. "
            f"Please use your search_web tool to query: "
            f"'{query} specifications mm datasheet site:manufacturer.com' "
            f"or fetch the product's spec page directly with WebFetch. "
            f"If those come back thin, use the Bright Data MCP tools as SKILL.md Step 1 "
            f"describes, then cache the page with --page. "
            f"Extract numeric dimensions and proceed to generate_model.py."
        )

    return result


def get_specs(query: str, force_refresh: bool = False, fetch_url: Optional[str] = None,
              page: Optional[Path] = None) -> dict:
    """
    Get specs for a query, using cache if available and fresh.
    A saved page (--page) always replaces the cached entry for its query.
    """
    cache = load_cache()
    key = cache_key(query)

    if page is None and not force_refresh and key in cache:
        entry = cache[key]
        if is_cache_fresh(entry):
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(entry["cached_at"])).days
            print(f"Cache hit (age: {age}d): {query}")
            return entry["result"]

    if page is not None:
        result = page_specs(page, query, fetch_url)
    else:
        result = search_web(query, fetch_url=fetch_url)

    cache[key] = {
        "query": query,
        "cached_at": datetime.now(timezone.utc).isoformat(),
        "result": result,
    }
    save_cache(cache)
    return result


def list_cache() -> None:
    cache = load_cache()
    if not cache:
        print("Cache is empty.")
        return

    print(f"\nCached specs ({len(cache)} entries):\n")
    for key, entry in cache.items():
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(entry["cached_at"])).days
        fresh = "fresh" if age < CACHE_TTL_DAYS else "stale"
        print(f"  [{key}] [{fresh}] {entry['query']}")
        print(f"         cached: {entry['cached_at'][:10]} ({age}d ago)")
        result = entry["result"]
        if result.get("answer"):
            print(f"         answer: {result['answer'][:80]}")
        elif result.get("abstract"):
            print(f"         abstract: {result['abstract'][:80]}...")
        print()


def clear_cache() -> None:
    if CACHE_FILE.exists():
        CACHE_FILE.unlink()
        print(f"Cache cleared: {CACHE_FILE}")
    else:
        print("No cache file found.")


def print_result(result: dict) -> None:
    print(f"\n{'='*60}")
    print(f"  Query: {result['query']}")
    print(f"{'='*60}")
    print(f"  Status: {result.get('status', 'unknown')}")

    if result.get("answer"):
        print(f"\n  Answer: {result['answer']}")

    if result.get("abstract"):
        print(f"\n  Summary: {result['abstract']}")

    measurements = result.get("measurements", {})
    if measurements.get("all_mm_plausible"):
        print(f"\n  Extracted measurements (mm): {measurements['all_mm_plausible']}")
    if measurements.get("inch_values"):
        print(f"  (from inches): {measurements['inch_values']} → {[round(v*25.4,2) for v in measurements['inch_values']]}mm")

    if result.get("source"):
        print(f"\n  Source: {result['source']}")
        if result.get("source_url"):
            print(f"  URL: {result['source_url']}")

    if result.get("related"):
        print(f"\n  Related:")
        for r in result["related"]:
            print(f"    - {r[:100]}")

    if result.get("ai_next_steps"):
        print(f"\n  ACTION: {result['ai_next_steps']}")

    if result.get("error"):
        print(f"\n  Error: {result['error']}")

    print(f"\n  Searched: {result.get('searched_at', 'unknown')[:19]}")
    print(f"{'='*60}\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search for real part specifications before 3D modeling."
    )
    parser.add_argument("query", nargs="?", help="Part description to search for")
    parser.add_argument("--url", help="Fetch a specific URL for spec extraction (tier-2 fallback); "
                                      "with --page, the URL the page came from")
    parser.add_argument("--page", type=Path,
                        help="Extract and cache specs from a saved page (e.g. Bright Data markdown) "
                             "instead of fetching")
    parser.add_argument("--refresh", action="store_true", help="Force re-search even if cached")
    parser.add_argument("--json", action="store_true", dest="json_output",
                        help="Output as JSON")
    parser.add_argument("--list", action="store_true", help="List all cached entries")
    parser.add_argument("--clear", action="store_true", help="Clear the cache")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.list:
        list_cache()
        return

    if args.clear:
        clear_cache()
        return

    if not args.query:
        print("ERROR: Provide a search query.")
        print("Example: python3 search_specs.py \"Canon 40mm f2.8 lens outer diameter\"")
        sys.exit(1)

    if args.page is not None and not args.page.is_file():
        print(f"ERROR: --page file not found: {args.page}")
        sys.exit(1)

    result = get_specs(args.query, force_refresh=args.refresh, fetch_url=args.url, page=args.page)

    if args.json_output:
        print(json.dumps(result, indent=2))
    else:
        print_result(result)


if __name__ == "__main__":
    main()
