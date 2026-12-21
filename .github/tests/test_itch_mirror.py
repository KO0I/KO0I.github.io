import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import bsky_sync
import itch_mirror


def post(key, day, text="Gameplay #rasdFastwalkerLeague"):
    return {"uri": "at://did:plc:test/app.bsky.feed.post/" + key,
            "author": {"handle": bsky_sync.HANDLE, "did": "did:plc:test"},
            "record": {"createdAt": day + "T12:00:00Z", "text": text}}


def empty_ledger():
    return {"published": [], "pending": None}


class MirrorTests(unittest.TestCase):
    def test_queue_groups_one_source_day_and_excludes_mirrored_posts(self):
        first = post("first", "2026-10-20")
        second = post("second", "2026-10-20")
        later = post("later", "2026-10-21")
        old = post("old", "2026-10-19")
        today = post("today", "2026-12-20")
        unrelated = post("other", "2026-10-20", "#other")
        ledger = {"published": [{"uris": [first["uri"]]}], "pending": None}
        result = itch_mirror.queue([later, first, second, second, old, today, unrelated],
                                   ledger, date(2026, 10, 20), date(2026, 12, 19))
        self.assertEqual(list(result.items()), [(date(2026, 10, 20), [second]), (date(2026, 10, 21), [later])])

    def test_html_preserves_unicode_link_facets_and_escapes_markup(self):
        record = post("test", "2026-10-20", "🎮 <test> example.com")["record"]
        offset = len("🎮 <test> ".encode())
        record["facets"] = [{"index": {"byteStart": offset, "byteEnd": offset + 11},
                             "features": [{"$type": "app.bsky.richtext.facet#link", "uri": "https://example.com/?a=1&b=2"}]}]
        result = itch_mirror.rich_text(record)
        self.assertEqual(result, '🎮 &lt;test&gt; <a href="https://example.com/?a=1&amp;b=2">example.com</a>')

    def test_bundle_embeds_gif_and_screenshot_and_links_to_source(self):
        video = post("video", "2026-10-20")
        video["record"]["embed"] = {"$type": "app.bsky.embed.video", "video": {"ref": {"$link": "video"}}}
        video["embed"] = {"$type": "app.bsky.embed.video#view"}
        image = post("image", "2026-10-20")
        image["record"]["embed"] = {"$type": "app.bsky.embed.images", "images": [
            {"image": {"ref": {"$link": "image"}}, "alt": "Screenshot"}]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "testsrc2=size=240x160:rate=15:duration=1", "-c:v", "mpeg4", str(source)], check=True)
            video_bytes = source.read_bytes()
            screenshot_bytes = b"\x89PNG\r\n\x1a\n" + b"fixture"
            output = root / "preview"
            with patch.object(bsky_sync, "fetch_blob", side_effect=[video_bytes, screenshot_bytes]):
                bundle = itch_mirror.prepare_bundle(date(2026, 10, 20), [video, image], empty_ledger(), output)
            gif = output / "media" / "video.gif"
            self.assertLess(gif.stat().st_size, 3_000_000)
            probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                                       "stream=width,height,nb_frames", "-of", "json", str(gif)]))
            stream = probe["streams"][0]
            self.assertGreater(int(stream["nb_frames"]), 1)
            self.assertLessEqual(stream["width"], 240)
            self.assertLessEqual(stream["height"], 160)
            body = itch_mirror.render_body(bundle, "https://example.com/media/")
            self.assertIn("https://example.com/media/video.gif", body)
            self.assertIn("https://example.com/media/image-1.png", body)
            self.assertIn("Watch the full clip on Bluesky", body)
            self.assertIn(bsky_sync.web_url(video["uri"]), body)
            self.assertIn('src="media/video.gif"', (output / "preview.html").read_text())

    def test_duplicate_reconciliation_requires_source_and_media(self):
        source = post("video", "2026-10-20")
        entry = {"title": "RFL devlog — 2026-10-20", "uris": [source["uri"]],
                 "media_urls": ["https://example.com/video.gif"]}
        url = itch_mirror.PROJECT + "/devlog/123/rfl-devlog"
        rss = f'<rss><channel><item><title>{entry["title"]}</title><link>{url}</link></item></channel></rss>'.encode()
        content = f'<a href="{bsky_sync.web_url(source["uri"])}">Source</a>'
        with patch.object(itch_mirror, "read_public", side_effect=[rss, content.encode()]):
            self.assertIsNone(itch_mirror.find_published(entry))
        content += '<img src="https://example.com/video.gif">'
        with patch.object(itch_mirror, "read_public", side_effect=[rss, content.encode()]):
            self.assertEqual(itch_mirror.find_published(entry), url)

    def test_daily_limit_skips_all_network_calls_after_success(self):
        ledger = {"published": [{"published_on": "2026-12-20"}], "pending": None}
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), \
                patch.object(itch_mirror, "utc_today", return_value=date(2026, 12, 20)), \
                patch.object(itch_mirror, "load_ledger", return_value=ledger), \
                patch.object(bsky_sync, "fetch_feed") as fetch, \
                patch.object(sys, "argv", ["itch_mirror.py", "--publish"]):
            itch_mirror.main()
            fetch.assert_not_called()

    def test_pending_publication_pauses_new_posts(self):
        ledger = {"published": [], "pending": {"title": "previous", "uris": []}}
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), \
                patch.object(itch_mirror, "load_ledger", return_value=ledger), \
                patch.object(itch_mirror, "find_published", return_value=None), \
                patch.object(bsky_sync, "fetch_feed") as fetch, \
                patch.object(sys, "argv", ["itch_mirror.py", "--publish"]):
            with self.assertRaisesRegex(RuntimeError, "unconfirmed"):
                itch_mirror.main()
            fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
