#!/usr/bin/env python3
"""
search_specs.py — Web search + cache for real part specifications.

CRITICAL: Never fabricate dimensions. This script enforces the "search first" rule
by fetching real specs from the web and caching them locally to avoid redundant searches.

Usage:
    python3 search_specs.py "Canon EF 40mm f2.8 lens outer diameter"
    python3 search_specs.py "M3 hex nut width across flats"
    python3 search_specs.py "Raspberry Pi 4 board dimensions"
    python3 search_specs.py --list                    # show cached entries
    python3 search_specs.py --clear                   # clear cache
    python3 search_specs.py "query" --json            # JSON output for scripting

Cache file: specs_cache.json (in the same directory as this script)
"""

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

try:
    import requests
except ImportError:
    print("ERROR: Missing dependency. Run: pip install requests")
    sys.exit(1)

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


def search_web(query: str) -> dict:
    """
    Search DuckDuckGo Instant Answer API for part specifications.
    Falls back to a structured placeholder if no results found.
    """
    print(f"Searching: {query}")

    try:
        # DuckDuckGo Instant Answer API (no key required)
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
        source = data.get("AbstractSource", "")
        source_url = data.get("AbstractURL", "")
        answer = data.get("Answer", "").strip()
        related = [r.get("Text", "") for r in data.get("RelatedTopics", [])[:3] if r.get("Text")]

        result = {
            "query": query,
            "answer": answer if answer else None,
            "abstract": abstract if abstract else None,
            "source": source if source else "DuckDuckGo",
            "source_url": source_url if source_url else None,
            "related": related,
            "raw_response_keys": list(data.keys()),
            "searched_at": datetime.now(timezone.utc).isoformat(),
            "status": "found" if (abstract or answer) else "no_instant_answer",
        }

        if not abstract and not answer:
            print(f"  No instant answer found. Try a more specific query.")
            print(f"  Suggested: add brand, model number, or spec type")
            result["suggestion"] = (
                f"Try: '{query} mm specifications datasheet' or "
                f"check manufacturer website directly"
            )

        return result

    except requests.RequestException as e:
        return {
            "query": query,
            "error": str(e),
            "status": "search_failed",
            "searched_at": datetime.now(timezone.utc).isoformat(),
        }


def get_specs(query: str, force_refresh: bool = False) -> dict:
    """
    Get specs for a query, using cache if available and fresh.
    """
    cache = load_cache()
    key = cache_key(query)

    if not force_refresh and key in cache:
        entry = cache[key]
        if is_cache_fresh(entry):
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(entry["cached_at"])).days
            print(f"Cache hit (age: {age}d): {query}")
            return entry["result"]

    result = search_web(query)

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

    if result.get("source"):
        print(f"\n  Source: {result['source']}")
        if result.get("source_url"):
            print(f"  URL: {result['source_url']}")

    if result.get("related"):
        print(f"\n  Related:")
        for r in result["related"]:
            print(f"    - {r[:100]}")

    if result.get("suggestion"):
        print(f"\n  Suggestion: {result['suggestion']}")

    if result.get("error"):
        print(f"\n  Error: {result['error']}")

    print(f"\n  Searched: {result.get('searched_at', result.get('cached_at', 'unknown'))[:19]}")
    print(f"{'='*60}\n")

    print("  To use in generate_model.py:")
    print("  Manually extract dimensions from the result above, then run:")
    print("  python3 scripts/generate_model.py --outer-diameter <N> --height <N> ...")
    print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search for real part specifications before 3D modeling."
    )
    parser.add_argument("query", nargs="?", help="Part description to search for")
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

    result = get_specs(args.query, force_refresh=args.refresh)

    if args.json_output:
        print(json.dumps(result, indent=2))
    else:
        print_result(result)


if __name__ == "__main__":
    main()
