"""Open every link in plan.yaml and record what came back in plan/links.json."""

import html
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import httpx
import yaml

PLAN = Path(__file__).parent.parent / "plan"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def page_title(client: httpx.Client, url: str) -> str:
    """YouTube answers 200 for deleted videos, so ask its oEmbed endpoint instead."""
    if "youtube.com/watch" in url:
        answer = client.get("https://www.youtube.com/oembed", params={"url": url})
        answer.raise_for_status()
        return answer.json()["title"]
    answer = client.get(url)
    answer.raise_for_status()
    found = re.search(r"<title[^>]*>(.*?)</title>", answer.text, re.DOTALL)
    return html.unescape(found.group(1)).strip() if found else ""


def check(client: httpx.Client, url: str) -> dict:
    try:
        title = page_title(client, url)
        return {"verified": bool(title), "title": title, "checked": date.today().isoformat()}
    except httpx.HTTPError as error:
        return {"verified": False, "title": repr(error), "checked": date.today().isoformat()}


def main() -> int:
    plan = yaml.safe_load((PLAN / "plan.yaml").read_text(encoding="utf-8"))
    days = [day for week in plan["weeks"] for day in week["days"]]
    urls = list(dict.fromkeys(item["url"] for day in days for item in day["resources"]))
    with (
        httpx.Client(headers=HEADERS, follow_redirects=True, timeout=30) as client,
        ThreadPoolExecutor(6) as pool,
    ):
        results = dict(zip(urls, pool.map(lambda url: check(client, url), urls), strict=True))

    (PLAN / "links.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    for url, result in results.items():
        print("ok  " if result["verified"] else "DEAD", url, "|", result["title"])
    return sum(not result["verified"] for result in results.values())


if __name__ == "__main__":
    sys.exit(main())
