#!/usr/bin/env python3
"""Prepare and publish one day of RFL Bluesky posts as an itch.io devlog."""

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

import bsky_sync
from itch_gif import convert_video

PROJECT = "https://chipchirp.itch.io/rasd-fastwalker-league"
REPOSITORY = "KO0I/KO0I.github.io"
START_DATE = date(2026, 10, 20)
LEDGER = bsky_sync.ROOT / ".github" / "itch-mirror-state.json"
MEDIA_ROOT = Path("images/itch-devlogs")


def utc_today():
    return datetime.now(timezone.utc).date()


def created_at(post):
    return datetime.fromisoformat(post["record"]["createdAt"].replace("Z", "+00:00")).astimezone(timezone.utc)


def load_ledger(path=LEDGER):
    if not path.exists():
        return {"published": [], "pending": None}
    return json.loads(path.read_text(encoding="utf-8"))


def queue(posts, ledger, start, through):
    """Group unmirrored original posts by their source day, oldest first."""
    known = {uri for entry in ledger["published"] for uri in entry["uris"]}
    unique = {post["uri"]: post for post in bsky_sync.tagged_posts(posts)}
    days = {}
    for post in sorted(unique.values(), key=lambda item: (created_at(item), item["uri"])):
        day = created_at(post).date()
        if start <= day <= through and post["uri"] not in known:
            days.setdefault(day, []).append(post)
    return days


def title_for(day, ledger):
    count = sum(entry["source_date"] == day.isoformat() for entry in ledger["published"])
    title = f"RFL devlog — {day.isoformat()}"
    return f"{title} (part {count + 1})" if count else title


def rich_text(record):
    """Restore Bluesky links using byte offsets and escape all post content."""
    raw = record.get("text", "").encode("utf-8")
    parts = []
    last = 0
    for facet in sorted(record.get("facets", []), key=lambda item: item["index"]["byteStart"]):
        start, end = facet["index"]["byteStart"], facet["index"]["byteEnd"]
        if not last <= start < end <= len(raw):
            continue
        for feature in facet["features"]:
            if feature["$type"] == "app.bsky.richtext.facet#link":
                url = feature["uri"]
            elif feature["$type"] == "app.bsky.richtext.facet#mention":
                url = "https://bsky.app/profile/" + feature["did"]
            else:
                continue
            if urlsplit(url).scheme not in ("http", "https"):
                continue
            parts.append(html.escape(raw[last:start].decode("utf-8")))
            parts.append(f'<a href="{html.escape(url, quote=True)}">{html.escape(raw[start:end].decode("utf-8"))}</a>')
            last = end
            break
    parts.append(html.escape(raw[last:].decode("utf-8")))
    return "".join(parts).replace("\n", "<br>")


def save_media(post, directory):
    key = post["uri"].rsplit("/", 1)[-1]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", key) or key in (".", ".."):
        raise ValueError("Invalid Bluesky post identifier")
    embed = post["record"].get("embed") or {}
    media = embed.get("media", embed)
    saved = []
    if media.get("$type") == "app.bsky.embed.images":
        views = bsky_sync.view_images(post)
        for index, image in enumerate(media["images"]):
            fallback = views[index].get("fullsize") if index < len(views) else None
            data = bsky_sync.fetch_blob(post, image["image"], fallback)
            extension = bsky_sync.sniff_ext(data)
            if extension is None:
                raise RuntimeError(f"Unsupported image in {key}")
            name = f"{key}-{index + 1}{extension}"
            (directory / name).write_bytes(data)
            saved.append({"filename": name, "alt": image.get("alt", "")})
    elif media.get("$type") == "app.bsky.embed.video":
        name = f"{key}.gif"
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "video.mp4"
            source.write_bytes(bsky_sync.fetch_blob(post, media["video"]))
            convert_video(source, directory / name)
        saved.append({"filename": name, "alt": media.get("alt") or "Animated gameplay preview"})
    return saved


def render_body(bundle, media_prefix):
    day = bundle["source_date"]
    lines = [f"<p>Development updates originally shared on Bluesky on {day}.</p>"]
    for entry in bundle["posts"]:
        if entry["text_html"]:
            lines.append(f"<p>{entry['text_html']}</p>")
        for media in entry["media"]:
            src = media_prefix + quote(media["filename"])
            alt = html.escape(media["alt"], quote=True)
            lines.append(f'<p><img src="{html.escape(src, quote=True)}" alt="{alt}"></p>')
        label = "Watch the full clip on Bluesky" if entry["video"] else "Original Bluesky post"
        lines.append(f'<p><a href="{html.escape(entry["source"], quote=True)}">{label}</a></p>')
        if entry is not bundle["posts"][-1]:
            lines.append("<hr>")
    lines.append(f'<p><a href="{PROJECT}">Playtest RASD Fastwalker League on itch.io.</a></p>')
    return "\n".join(lines)


def prepare_bundle(day, posts, ledger, output):
    output.mkdir(parents=True, exist_ok=False)
    media_dir = output / "media"
    media_dir.mkdir()
    bundle = {"title": title_for(day, ledger), "source_date": day.isoformat(),
              "uris": [post["uri"] for post in posts], "posts": []}
    for post in posts:
        bundle["posts"].append({
            "source": bsky_sync.web_url(post["uri"]),
            "text_html": rich_text(post["record"]),
            "video": bsky_sync.view_media(post).get("$type") == "app.bsky.embed.video#view",
            "media": save_media(post, media_dir),
        })
    (output / "manifest.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "preview.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>' + html.escape(bundle["title"]) +
        '</title><style>body{max-width:760px;margin:2rem auto;padding:0 1rem;font:16px/1.6 system-ui}img{max-width:100%;height:auto}</style>' +
        "<h1>" + html.escape(bundle["title"]) + "</h1>\n" + render_body(bundle, "media/") + "\n</html>", encoding="utf-8")
    return bundle


def git(*args, capture=False):
    result = subprocess.run(["git", *args], cwd=bsky_sync.ROOT, check=True,
                            text=True, stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def commit_and_push(path, message):
    git("add", "--", str(path))
    if git("diff", "--cached", "--name-only", "--", str(path), capture=True):
        git("commit", "-m", message, "--", str(path))
        git("push")
    return git("rev-parse", "HEAD", capture=True)


def checkpoint(ledger):
    LEDGER.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    commit_and_push(LEDGER, "Record itch.io mirror progress")


def publish_media(bundle, output):
    files = list((output / "media").iterdir())
    relative = MEDIA_ROOT / bundle["source_date"]
    if not files:
        return ""
    destination = bsky_sync.ROOT / relative
    destination.mkdir(parents=True, exist_ok=True)
    for source in files:
        shutil.copy2(source, destination / source.name)
    commit = commit_and_push(destination, "Archive itch.io devlog media")
    # The immutable commit URL is immediately usable even if the Pages build lags.
    prefix = f"https://raw.githubusercontent.com/{REPOSITORY}/{commit}/{relative.as_posix()}/"
    for source in files:
        url = prefix + quote(source.name)
        for attempt in range(5):
            try:
                with urlopen(Request(url, method="HEAD", headers={"User-Agent": bsky_sync.UA}), timeout=20):
                    break
            except OSError:
                if attempt == 4:
                    raise RuntimeError(f"Published asset is not accessible: {source.name}")
                time.sleep(3)
    return prefix


def read_public(url):
    with urlopen(Request(url, headers={"User-Agent": bsky_sync.UA}), timeout=30) as response:
        return response.read()


def find_published(entry):
    """Check the public devlog feed and body before accepting a publication."""
    root = ElementTree.fromstring(read_public(PROJECT + "/devlog.rss"))
    for item in root.findall("./channel/item"):
        if item.findtext("title") != entry["title"]:
            continue
        url = item.findtext("link", "")
        if not url.startswith(PROJECT + "/devlog/"):
            continue
        body = html.unescape(read_public(url).decode("utf-8"))
        if all(bsky_sync.web_url(uri) in body for uri in entry["uris"]) and all(
            url in body for url in entry.get("media_urls", [])
        ):
            return url
    return None


def complete(ledger, url):
    entry = ledger["pending"]
    entry.update({"url": url, "published_on": utc_today().isoformat()})
    ledger["published"].append(entry)
    ledger["pending"] = None
    checkpoint(ledger)
    print(f"Published itch.io devlog: {url}")


def publish(bundle, output, ledger):
    from itch_editor import open_editor, verify_published_page

    if not os.environ.get("ITCH_STORAGE_STATE"):
        raise RuntimeError("Configure the authenticated itch.io browser session before publishing.")
    entry = {key: bundle[key] for key in ("title", "source_date", "uris")}
    with open_editor(os.environ["ITCH_STORAGE_STATE"]) as editor:
        prefix = publish_media(bundle, output)
        entry["media_urls"] = [prefix + quote(media["filename"]) for post in bundle["posts"] for media in post["media"]]
        submit = editor.prepare(bundle["title"], render_body(bundle, prefix))
        # A crash after clicking Save could otherwise create a duplicate.
        ledger["pending"] = entry
        checkpoint(ledger)
        submit.click(timeout=30_000)
        editor.page.wait_for_url(re.compile(re.escape(PROJECT) + r"/devlog/\d+/"), wait_until="domcontentloaded", timeout=60_000)
        url = verify_published_page(editor.page, entry)
    if not url:
        raise RuntimeError("Publication is unconfirmed. The next run will reconcile the pending devlog.")
    complete(ledger, url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("itch-preview"))
    parser.add_argument("--start-date", type=date.fromisoformat, default=START_DATE)
    parser.add_argument("--source-date", type=date.fromisoformat, help="Preview a particular source date.")
    parser.add_argument("--max-pages", type=int, default=40)
    parser.add_argument("--list", action="store_true", help="List queued dates without downloading media.")
    parser.add_argument("--publish", action="store_true", help="Publish one queued day through GitHub Actions.")
    args = parser.parse_args()
    if args.publish and (os.environ.get("GITHUB_ACTIONS") != "true" or args.source_date or args.list):
        parser.error("Publication is scheduled through GitHub Actions and always uses the next queued day.")
    ledger = load_ledger()
    if ledger["pending"] and args.publish:
        try:
            url = find_published(ledger["pending"])
        except HTTPError as error:
            if error.code != 429:
                raise
            url = None
        if not url and os.environ.get("ITCH_STORAGE_STATE"):
            from itch_editor import reconcile_published
            url = reconcile_published(os.environ["ITCH_STORAGE_STATE"], ledger["pending"])
        if not url:
            raise RuntimeError("A previous attempt is unconfirmed; inspect the itch.io dashboard before retrying.")
        complete(ledger, url)
        return
    today = utc_today()
    if args.publish and any(entry["published_on"] == today.isoformat() for entry in ledger["published"]):
        print("Today's itch.io devlog has already been published.")
        return
    # A daily source group is complete at midnight UTC; preview may inspect today.
    through = today - timedelta(days=1) if args.publish else today
    days = queue(bsky_sync.fetch_feed(args.max_pages), ledger, args.start_date, through)
    print(f"{sum(map(len, days.values()))} posts across {len(days)} queued devlog dates.")
    if args.list:
        for day, posts in days.items():
            print(f"{day}: {len(posts)} post(s)")
        return
    day = args.source_date or next(iter(days), None)
    if day not in days:
        print("No queued devlog for this date.")
        return
    bundle = prepare_bundle(day, days[day], ledger, args.output)
    print(f"Prepared {bundle['title']} with {len(bundle['posts'])} post(s).")
    if args.publish:
        publish(bundle, args.output, ledger)


if __name__ == "__main__":
    main()
