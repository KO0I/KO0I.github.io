#!/usr/bin/env python3
"""Build a video-thumbnail gallery from Bluesky posts.

Downloads the thumbnail of every video post to assets/bluesky/ and writes
_data/bluesky.json for the gallery page (_pages/videos.html). Re-running is
incremental: existing thumbnails are kept, and bluesky.json is rebuilt from
the live feed (so deleted posts drop out).
"""

import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HANDLE = "sesheta.chipchirp.digital"
API = "https://public.api.bsky.app/xrpc/"
UA = "chipchirp-digital-bsky-thumbnails/1.0 (https://chipchirp.digital)"
ROOT = Path(__file__).resolve().parents[1]


class TemporaryFailure(Exception):
    pass


def fetch(url):
    req = Request(url, headers={"User-Agent": UA})
    for delay in (1, 2, 4, None):
        try:
            with urlopen(req, timeout=30) as response:
                return response.read()
        except (URLError, TimeoutError, ConnectionError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
                if exc.code not in (408, 429, 500, 502, 503, 504):
                    raise
            if delay is None:
                raise TemporaryFailure(str(exc)) from exc
            print(f"Bluesky request failed ({exc}), retrying in {delay}s", flush=True)
            time.sleep(delay)


def collect(dest, staging):
    profile = json.loads(fetch(
        API + "app.bsky.actor.getProfile?" + urlencode({"actor": HANDLE})
    ))
    did = profile["did"]
    items, seen = [], set()
    cursor = None

    while True:
        params = {"actor": did, "limit": 100}
        if cursor:
            params["cursor"] = cursor
        page = json.loads(fetch(
            API + "app.bsky.feed.getAuthorFeed?" + urlencode(params)
        ))

        for entry in page["feed"]:
            post = entry["post"]
            if post["author"]["did"] != did or post["uri"] in seen:
                continue
            seen.add(post["uri"])

            embed = post.get("embed", {})
            embed = embed.get("media", embed)
            if embed.get("$type") != "app.bsky.embed.video#view":
                continue
            if not embed.get("thumbnail"):
                continue

            key = post["uri"].rsplit("/", 1)[-1]
            filename = f"{key}.jpg"
            target = dest / filename
            if not target.exists():
                (staging / filename).write_bytes(fetch(embed["thumbnail"]))

            items.append({
                "image": f"/assets/bluesky/{filename}",
                "text": " ".join(post["record"].get("text", "").split()),
                "url": f"https://bsky.app/profile/{did}/post/{key}",
                "date": post["record"]["createdAt"],
            })

        cursor = page.get("cursor")
        if not cursor:
            break
        time.sleep(0.2)

    items.sort(key=lambda item: item["date"], reverse=True)
    return items


def main(root=ROOT):
    dest = root / "assets/bluesky"
    dest.mkdir(parents=True, exist_ok=True)
    gallery = root / "_data/bluesky.json"
    # The workflow commits the entire thumbnail directory alongside new posts.
    with TemporaryDirectory(dir=dest) as temporary:
        staging = Path(temporary)
        try:
            items = collect(dest, staging)
        except TemporaryFailure as exc:
            if not gallery.is_file() or not isinstance(json.loads(gallery.read_text(encoding="utf-8")), list):
                raise
            print(f"::warning::Keeping previous Bluesky gallery after retries ({exc})")
            return

        for thumbnail in staging.iterdir():
            thumbnail.replace(dest / thumbnail.name)

    gallery.parent.mkdir(exist_ok=True)
    gallery.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(items)} video thumbnail entries.")


if __name__ == "__main__":
    main()
