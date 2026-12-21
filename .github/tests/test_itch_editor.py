import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from itch_editor import Editor
from playwright.sync_api import sync_playwright


class EditorTests(unittest.TestCase):
    def test_editor_fills_rich_content_selects_publication_and_waits_for_save(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
            try:
                page = browser.new_page()
                page.route("https://example.com/**", lambda route: route.abort())
                page.set_content('''<form>
                  <label>Title <input name="post[title]"></label>
                  <select name="post[type]"><option value="major">Major update</option>
                  <option value="general">General update or announcement</option></select>
                  <div contenteditable="true"></div>
                  <label>Visibility <input type="checkbox" name="post[published]"> Published</label>
                  <div class="listed_attachments"><div class="file_attachment"><button type="button" onclick="this.parentNode.remove()">Remove</button></div></div>
                  <button type="submit">Save</button>
                </form>
                <script>window.submits = 0; document.querySelector('form').onsubmit = event => {
                  event.preventDefault(); window.submits++;
                };</script>''')
                editor = Editor(page)
                save = editor.prepare("RFL devlog", '<p>Gameplay</p><img src="https://example.com/clip.gif"><a href="https://bsky.app/post">Original</a>')
                self.assertEqual(page.get_by_label("Title").input_value(), "RFL devlog")
                self.assertEqual(page.locator("select").input_value(), "general")
                self.assertTrue(page.locator('input[name="post[published]"]').is_checked())
                self.assertEqual(page.locator("[contenteditable] img").get_attribute("src"), "https://example.com/clip.gif")
                self.assertEqual(page.locator(".file_attachment").count(), 0)
                self.assertEqual(page.evaluate("window.submits"), 0)
                save.click()
                self.assertEqual(page.evaluate("window.submits"), 1)
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
