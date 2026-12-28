"""Exercise the nested Everlasting Dance Party branch on a built Jekyll site."""
import argparse
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def run(site, executable):
    # Serve the build from disk, keeping external artwork out of the test.
    def serve(route):
        url = urlsplit(route.request.url)
        path = (site / url.path.lstrip('/')).resolve()
        if path.is_dir():
            path /= 'index.html'
        if url.hostname == 'timeline.test' and path.is_relative_to(site) and path.is_file():
            route.fulfill(path=path)
        else:
            route.abort()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable)
        page = browser.new_page(reduced_motion='reduce')
        page.route('**/*', serve)
        page.goto('https://timeline.test/culture-history/?timeline=dance-party')
        entries = page.locator('.culture-entry')
        expect(page.locator('.culture-branch-brief h2')).to_have_text(
            'Culture → Ulterior → Everlasting Dance Party')
        expect(page.locator('.culture-branch-brief__rating span')).to_have_text(
            ['Tendency 61%', 'Convertcraft 94%', 'Self-assessed 99%'])
        expect(page.locator('#culture-formed, #ulterior-elench-split')).to_have_count(2)
        expect(page.locator('#esperi-excession, #ulterior-gzilt-sublimation')).to_have_count(0)
        expect(page.locator('#ulterior-elench-split .culture-card__source')).to_contain_text('chapter 3.2')

        dating = page.locator('#culture-dating')
        dating.select_option('fan-canon')
        expect(entries).to_have_count(8)
        expect(page.locator('.culture-gap')).to_have_text('≈ 1,500 years')
        expect(entries.locator('.culture-card__source li')).to_have_text([
            'EDP branch — authorial — ' + ref for ref in [
                'Empire setup', 'Founding', 'Recruitment', 'The Dereliction',
                'Understanding, terms', 'Establishment', 'Citizenship', 'Status',
            ]
        ])
        expect(entries.last.locator('.culture-card__date span').first).to_have_text('present')
        dating.select_option('')
        page.locator('#culture-source').select_option('EDP branch — authorial')
        expect(entries).to_have_count(8)
        for method, count in [('inferred', 6), ('explicit', 1), ('instrument', 1)]:
            dating.select_option(method)
            expect(entries).to_have_count(count)

        agreement = page.locator('#dance-party-soglan-understanding .culture-card')
        agreement.press('Enter')
        expect(agreement.locator('.culture-card__details')).to_contain_text('Signed instrument')
        expect(agreement).to_have_attribute('aria-expanded', 'true')
        expect(entries.locator('.culture-entry__marker')).to_have_css('rotate', '45deg')

        child_rail = page.locator('.culture-secondary-rail[data-timeline="dance-party"]')
        page.locator('button[data-timeline="ulterior"]').click()
        expect(dating).to_have_value('')
        expect(child_rail).to_have_count(1)
        expect(page.locator('#ulterior-gzilt-sublimation')).to_have_count(1)
        page.locator('button[data-timeline="culture"]').click()
        expect(child_rail).to_have_count(0)
        expect(page.locator('#esperi-excession')).to_have_count(1)
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--executable-path')
    args = parser.parse_args()
    run(args.site.resolve(), args.executable_path)
