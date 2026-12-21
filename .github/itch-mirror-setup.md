# Daily RFL devlog mirror

The [itch.io mirror workflow](workflows/itch-mirror.yml) publishes to [RASD Fastwalker League](https://chipchirp.itch.io/rasd-fastwalker-league). It checks the original Bluesky account for `#rasdFastwalkerLeague` and starts the archive on **October 20, 2026**. Posts from the same UTC calendar day become one devlog. The oldest unmirrored day is published first, at most one devlog per UTC day, on the scheduled run at 16:17 UTC. After catching up, it keeps mirroring completed source days as new posts arrive.

Each devlog keeps the original captions, links, image alt text and screenshots. Native Bluesky videos are converted by FFmpeg into looping GIFs under 2.95 MB, up to 12 seconds long, with a link to watch the complete clip on Bluesky. The workflow commits the media to `images/itch-devlogs/` in the Pages repository and embeds immutable GitHub-hosted URLs. This avoids relying on itch.io to transcode videos or GIFs.

## Authenticate the devlog editor

Itch.io does not document an API for creating devlogs. Butler uploads builds, so this workflow uses the ordinary authenticated devlog editor through Playwright. Set up its dedicated session once on your computer (the browser opens for manual sign-in).

```sh
python3 -m venv /tmp/itch-mirror-venv
/tmp/itch-mirror-venv/bin/pip install playwright==1.57.0
/tmp/itch-mirror-venv/bin/python -m playwright install chromium
gh auth status
/tmp/itch-mirror-venv/bin/python tools/itch_editor.py --save-secret
```

The helper opens the RFL dashboard using a fresh browser context. Sign in to itch.io and wait for the new devlog editor to open. It checks that the editor can be filled without saving or publishing the preview, then stores the authenticated itch.io browser state directly in the GitHub Actions repository secret `ITCH_STORAGE_STATE`. It needs GitHub CLI access to this repository's secrets. The session is treated as an account credential, so renew it with the same helper if itch.io requires another login. No itch.io password or Butler API key is needed by the workflow.

## Preview and activate

Run **Actions → Mirror RFL devlogs to itch.io → Run workflow** with its default `preview` mode. Optionally enter a source date (e.g. `2026-10-21` to preview a video). Download and extract the `itch-devlog-preview` artifact, then open `preview.html` in a browser. The default preview chooses the next available date. Preview never signs into or publishes on itch.io.

For a local preview or queue listing, run from the repository root:

```sh
python3 tools/itch_mirror.py --list
python3 tools/itch_mirror.py --source-date 2026-10-21 --output /tmp/itch-one-day
```

In **Settings → Secrets and variables → Actions → Variables**, set `ITCH_PUBLISH_ENABLED` to `true` to enable daily publishing. Dispatch `publish` to run the first day immediately, or wait for the next schedule. Thereafter the workflow processes at most one completed source date per UTC day. Set the variable to `false` to pause it. The original publication dates appear in titles; new itch.io posts are published at the current time.

## Progress and recovery

The public progress ledger is `.github/itch-mirror-state.json` (created on first publication). It stores the original Bluesky URIs, the itch.io title and URL, and the UTC publication day. A rerun excludes mirrored source URIs and enforces the daily limit. Before clicking the editor's save button, the workflow records a pending entry; after publishing it verifies the public devlog feed and the original links and media URLs on the resulting page. If the workflow is interrupted, the next run reconciles that entry against the public feed.

If a pending entry cannot be confirmed, check the RFL devlog dashboard. If the entry exists as a draft or published post, finish or correct that same entry; once it appears in the public feed with the expected links and media, the next run reconciles it. If you establish that the editor never created a devlog, clear the pending entry by setting `"pending": null` in the ledger and commit the change. A later run will retry that source date. The preview artifact is retained even when a publication attempt fails.
