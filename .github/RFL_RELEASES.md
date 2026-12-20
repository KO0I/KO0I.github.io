# RFL releases on Pages

The [private browser release workflow](https://github.com/KO0I/rasd-fastwalker-league-js/blob/main/release/README.md) builds the game and preserves the approved ZIP before requesting Pages. This site checks out only public sources and builds Jekyll with the public submodules and existing CNAME.

## Normal release

The private workflow sends the new artifact ID with `rotate_nightly=true`. The receiver reads the live [deployment receipt](https://chipchirp.digital/rfl/deployment.json) and verifies the previous Nightly and the incoming build against their private Releases. Both must be successful production builds marked for Pages.

- **Stable** at `/rfl/` serves the previous Nightly. On the first rotation it serves the existing single release.
- **Nightly** at `/rfl/nightly/` serves the requested build. Repeating that request preserves both versions.
- Each viewer has a dropdown with both release labels. Switching reloads the game and retains the URL query and fragment.

The receiver verifies the original files before replacing the label in each entry page. Each directory has its own `version.json` with the served file hashes and a `deployment.json` with the private ZIP digest, source commit, producer run, artifact ID, Release tag and original index hash. The Stable receipt also includes the Nightly receipt under `nightly`. Check both IDs after deployment. A successful dispatch alone does not confirm publication.

## Validation and recovery

Run `python3 -m unittest discover -s .github/scripts -p 'test_*.py' -v` and `actionlint .github/workflows/pages-with-rfl.yml` locally. Use **Pages with private RFL browser artifact** on `master` with `dry_run=true` to assemble the site without uploading or publishing it.

| Goal | Artifact ID | Rotate Nightly |
| --- | --- | --- |
| Revalidate the live site, including both versions when paired | Leave blank | Off |
| Validate a private preview | Preview ID | Off |
| Rehearse a paired release | New preserved Pages ID | On |
| Bootstrap or restore a single version | Preserved production ID | Off |

Only explicit requests with a production ID, `dry_run=false` and `RFL_PAGES_ENABLED=true` can deploy. Normal site pushes validate the current deployment. To restore an entire pair and its matching site, restore a verified Pages checkpoint. A missing or inconsistent live receipt blocks rotation. A single-version restore can recover the site without reading that receipt.

## Credentials and activation

- Restrict the public `rfl-artifact-read` and `github-pages` environments to `master` and the private `rfl-public-handoff` environment to `main`.
- Store `RFL_ARTIFACTS_TOKEN` in `rfl-artifact-read`. Restrict it to the private game repository with Contents read for preserved Releases, Actions read for preview validation and Metadata read. Keep the token away from PR code.
- Store `RFL_SITE_DISPATCH_TOKEN` in the private handoff environment with Actions write and Metadata read on this site repository only.
- Keep `RFL_PAGES_ENABLED` disabled during initial setup. After review, select GitHub Actions as the Pages source, keep the custom domain and HTTPS, and enable the variable. Only the deploy job receives Pages write and ID-token write.
