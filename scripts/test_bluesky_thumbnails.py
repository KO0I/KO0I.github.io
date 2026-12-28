import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

spec = importlib.util.spec_from_file_location("bluesky_thumbnails", Path(__file__).with_name("bluesky_thumbnails.py"))
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def response(data):
    return io.BytesIO(json.dumps(data).encode())


def error(code=503):
    return HTTPError("https://example.org", code, "Unavailable", {}, None)


class GalleryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.gallery = self.root / "_data/bluesky.json"
        self.gallery.parent.mkdir()
        self.previous = '[{"image": "old.jpg"}]'
        self.gallery.write_text(self.previous)
        for obj, name in [(sync, "urlopen"), (sync.time, "sleep")]:
            mock = patch.object(obj, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)

    def test_retries_same_cursor_and_rebuilds_gallery(self):
        self.urlopen.side_effect = [
            response({"did": "me"}), response({"feed": [], "cursor": "next"}),
            error(), response({"feed": []}),
        ]
        sync.main(self.root)
        urls = [call.args[0].full_url for call in self.urlopen.call_args_list]
        self.assertIn("cursor=next", urls[2])
        self.assertEqual(urls[2], urls[3])
        self.assertEqual(json.loads(self.gallery.read_text()), [])

    def test_failed_second_page_preserves_gallery_and_discards_download(self):
        post = {
            "author": {"did": "me"}, "uri": "at://me/post/new",
            "record": {"createdAt": "2026-12-28"},
            "embed": {"$type": "app.bsky.embed.video#view", "thumbnail": "https://example.org/new.jpg"},
        }
        self.urlopen.side_effect = [
            response({"did": "me"}), response({"feed": [{"post": post}], "cursor": "next"}),
            io.BytesIO(b"jpeg"), *[error() for _ in range(4)],
        ]
        with patch("sys.stdout", new_callable=io.StringIO) as log:
            sync.main(self.root)
        self.assertIn("::warning::", log.getvalue())
        self.assertEqual(self.urlopen.call_count, 7)
        self.assertEqual(self.gallery.read_text(), self.previous)
        self.assertEqual(list((self.root / "assets/bluesky").iterdir()), [])

    def test_outage_without_previous_gallery_fails(self):
        self.gallery.unlink()
        self.urlopen.side_effect = error()
        with self.assertRaises(sync.TemporaryFailure):
            sync.main(self.root)

    def test_bad_request_fails_immediately(self):
        self.urlopen.side_effect = error(400)
        with self.assertRaises(HTTPError):
            sync.main(self.root)
        self.sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
