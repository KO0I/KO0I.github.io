#!/usr/bin/env python3
"""Use itch.io's normal devlog editor through an authenticated Playwright session."""

import argparse
import json
import re
import shutil
import subprocess
from contextlib import contextmanager
from urllib.parse import urlsplit

from itch_mirror import PROJECT, REPOSITORY
import bsky_sync
import html

GAME_ID = "4674106"
DASHBOARD = f"https://itch.io/dashboard/game/{GAME_ID}/devlog"


def one_visible(*locators):
    for locator in locators:
        visible = locator.filter(visible=True)
        if visible.count() == 1:
            return visible.first
    return None


def require(locator, description):
    if locator is None:
        raise RuntimeError(f"Could not uniquely identify the itch.io {description}. Inspect the editor before retrying.")
    return locator


def new_post(page, timeout=20_000, navigate=True):
    if navigate:
        page.goto(DASHBOARD, wait_until="domcontentloaded")
    if urlsplit(page.url).path.startswith("/login") and timeout < 60_000:
        raise RuntimeError("The itch.io session has expired. Sign in again with the setup helper.")
    new = page.get_by_text("Write a new post", exact=True)
    new.wait_for(state="visible", timeout=timeout)
    if urlsplit(page.url).hostname != "itch.io" or GAME_ID not in page.url:
        raise RuntimeError("The authenticated RFL dashboard was not loaded.")
    new.click()
    page.wait_for_load_state("domcontentloaded")
    if urlsplit(page.url).hostname != "itch.io":
        raise RuntimeError("The devlog editor navigated outside itch.io.")
    return Editor(page)


class Editor:
    def __init__(self, page):
        self.page = page

    def title_field(self):
        self.page.locator("form").first.wait_for(state="attached")
        return require(one_visible(
            self.page.get_by_label(re.compile(r"^\s*(?:Post )?Title\b", re.I)),
            self.page.locator('input[name="post[title]"], input[name="title"], input[name="devlog[title]"]'),
        ), "devlog title field")

    def insert_body(self, form, body):
        html_button = one_visible(
            form.locator('[title="HTML"], [aria-label="HTML"], .redactor-btn-html, .redactor-toolbar [rel="html"]'),
            form.get_by_text("<>", exact=True),
        )
        if html_button is not None:
            html_button.click()
            source = require(one_visible(form.locator("textarea")), "HTML source editor")
            source.fill(body)
            # Redactor synchronizes its real form field on keyboard events.
            source.press("End")
            source.press("Space")
            source.press("Backspace")
            html_button.click()
        else:
            # Insert rich HTML through the browser's editing command, which emits
            # the same input event as pasting formatted content.
            editable = require(one_visible(form.locator('[contenteditable="true"]')), "rich text editor")
            editable.evaluate("""(element, body) => {
                element.focus();
                const range = document.createRange();
                range.selectNodeContents(element);
                const selection = window.getSelection();
                selection.removeAllRanges(); selection.addRange(range);
                if (!document.execCommand('insertHTML', false, body)) throw Error('HTML insertion failed');
                element.dispatchEvent(new Event('input', {bubbles: true}));
                element.blur();
            }""", body)

        # Check that source links and media survived the editor's sanitization.
        editable = require(one_visible(form.locator('[contenteditable="true"]')), "rich text editor")
        retained = editable.evaluate("""(element, source) => {
            const expected = new DOMParser().parseFromString(source, 'text/html');
            return ['a[href]', 'img[src]'].every(selector => {
                const attribute = selector.startsWith('a') ? 'href' : 'src';
                const present = Array.from(element.querySelectorAll(selector), node => node.getAttribute(attribute));
                return Array.from(expected.querySelectorAll(selector)).every(node => present.includes(node.getAttribute(attribute)));
            });
        }""", body)
        if not retained:
            raise RuntimeError("itch.io removed a source link or image from the editor; publication stopped.")
        submitted = form.locator('textarea[name="post[body]"]')
        if submitted.count() == 1 and not submitted.evaluate('''(field, source) => {
            const actual = new DOMParser().parseFromString(field.value, "text/html");
            const expected = new DOMParser().parseFromString(source, "text/html");
            return actual.body.textContent.trim() === expected.body.textContent.trim() &&
                ["a[href]", "img[src]"].every(selector => {
                    const attr = selector.startsWith("a") ? "href" : "src";
                    const values = Array.from(actual.querySelectorAll(selector), element => element.getAttribute(attr));
                    return Array.from(expected.querySelectorAll(selector)).every(element => values.includes(element.getAttribute(attr)));
                });
        }''', body):
            raise RuntimeError("The submitted rich-text field did not synchronize; publication stopped.")

    def prepare(self, title, body):
        field = self.title_field()
        form = field.locator("xpath=ancestor::form[1]")
        field.fill(title)
        self.insert_body(form, body)

        # The editor preselects recent build uploads. Archive devlogs only
        # include the source post media.
        attachments = form.locator(".listed_attachments .file_attachment").get_by_role("button", name="Remove", exact=True)
        while attachments.count():
            attachments.first.click()

        # Do not mark archive entries as a major game launch or update.
        for select in form.locator("select:visible").all():
            general = select.locator("option").filter(has_text=re.compile(r"^\s*General (?:update|post|announcement)", re.I))
            if general.count() == 1:
                select.select_option(value=general.get_attribute("value"))
            major = select.locator("option:checked").filter(has_text=re.compile(r"^\s*Major (?:update|launch)", re.I))
            if major.count():
                raise RuntimeError("The post type is marked as a major update; choose a general devlog type.")
        general = one_visible(form.get_by_label(re.compile(r"^\s*General (?:update|post|announcement)", re.I)))
        if general is not None and general.get_attribute("type") == "radio":
            general.check()

        # Visibility is explicitly switched from draft to published. Saving a
        # draft alone would not make it appear on the project page.
        public_label = re.compile(r"^\s*(?:Published|Public)\b", re.I)
        checkbox = form.locator('input[name="post[published]"][type="checkbox"]')
        radios = form.get_by_label(public_label)
        if checkbox.count() == 1:
            checkbox.check()
        elif radios.count() == 1 and radios.get_attribute("type") == "radio":
            published = radios.first
            if published.is_visible():
                published.check()
            else:
                label = require(one_visible(form.locator("label").filter(has_text=public_label)), "published visibility label")
                label.click()
            if not published.is_checked():
                raise RuntimeError("Could not select published visibility.")
        else:
            visibility = one_visible(form.get_by_label("Visibility", exact=True))
            if visibility is None or visibility.evaluate("el => el.tagName") != "SELECT":
                raise RuntimeError("Could not identify the published visibility control.")
            option = visibility.locator("option").filter(has_text=public_label)
            if option.count() != 1:
                raise RuntimeError("Could not identify the Published visibility option.")
            visibility.select_option(value=option.get_attribute("value"))

        return require(one_visible(
            form.get_by_role("button", name="Save & view", exact=True),
            form.get_by_role("button", name="Save", exact=True),
            form.get_by_role("button", name="Publish", exact=True),
        ), "devlog save button")


def verify_published_page(page, entry):
    if not page.url.startswith(PROJECT + "/devlog/"):
        return None
    content = html.unescape(page.content())
    sources = [bsky_sync.web_url(uri) for uri in entry["uris"]]
    if (page.get_by_text(entry["title"], exact=True).count() and
            page.get_by_text("PUBLISHED", exact=True).count() and
            all(url in content for url in sources + entry.get("media_urls", []))):
        return page.url
    return None


@contextmanager
def open_session(storage_state):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            context = browser.new_context(storage_state=json.loads(storage_state))
            yield context
        finally:
            browser.close()


@contextmanager
def open_editor(storage_state):
    with open_session(storage_state) as context:
        yield new_post(context.new_page())


def reconcile_published(storage_state, entry):
    with open_session(storage_state) as context:
        page = context.new_page()
        page.goto(DASHBOARD, wait_until="domcontentloaded")
        link = page.get_by_role("link", name=entry["title"], exact=True)
        if link.count() != 1:
            return None
        row = link.locator("xpath=ancestor::tr[1]")
        if not row.get_by_text("PUBLISHED", exact=True).count():
            return None
        url = link.get_attribute("href")
        if not url or not url.startswith(PROJECT + "/devlog/"):
            return None
        page.goto(url, wait_until="domcontentloaded")
        return verify_published_page(page, entry)


def setup_login(save_secret):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False, executable_path=shutil.which("chromium"))
        try:
            context = browser.new_context()
            page = context.new_page()
            print("Sign into itch.io in the opened browser. Waiting for the RFL devlog dashboard.", flush=True)
            page.goto(DASHBOARD, wait_until="domcontentloaded")
            if urlsplit(page.url).path.startswith("/login"):
                page.wait_for_url(re.compile(r"^https://itch\.io/(?!login(?:[/?]|$))"), timeout=300_000)
                page.goto(DASHBOARD, wait_until="domcontentloaded")
            editor = new_post(page, timeout=300_000, navigate=False)
            editor.prepare("RFL mirror setup preview", '<p>Setup preview</p><p><a href="https://chipchirp.digital/rfl/">RFL</a></p>')
            print("Authenticated RFL devlog editor passed an unsaved form preview.", flush=True)
            if save_secret:
                state = context.storage_state()
                state["cookies"] = [cookie for cookie in state["cookies"] if cookie["domain"].lstrip(".") == "itch.io"
                                    or cookie["domain"].endswith(".itch.io")]
                state["origins"] = [origin for origin in state["origins"] if urlsplit(origin["origin"]).hostname == "itch.io"]
                subprocess.run(["gh", "secret", "set", "ITCH_STORAGE_STATE", "--repo", REPOSITORY],
                               input=json.dumps(state), text=True, check=True)
                print("Authenticated browser session saved in GitHub Actions secrets.")
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-secret", action="store_true", help="Save the signed-in itch.io session as a GitHub Actions secret.")
    args = parser.parse_args()
    setup_login(args.save_secret)
