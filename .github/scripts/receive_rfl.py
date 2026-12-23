"""Receive verified browser bytes only. Never execute private repository code."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from string import Template
import tempfile
import time
import urllib.error

from browser_bundle import (REPO, REPO_ID, WORKFLOW, API, LIMIT, fetch, api, download,
                            validate_origin, inspect_bundle, load_preserved)

LIVE_RECEIPT = 'https://chipchirp.digital/rfl/deployment.json'

def unpack(data, artifact, run, output, dry_run, preserved_tag=None, paired=False):
    manifest, verified = inspect_bundle(data, artifact, run, dry_run)
    if paired:
        if not preserved_tag or manifest.get('site_handoff') is not True:
            raise ValueError('Pairs require preserved Pages releases')
        if any(name.startswith('nightly/') for name in verified):
            raise ValueError('Reserved nightly directory in browser bundle')
    sha = run['head_sha']
    output = Path(output)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    for name, content in verified.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    (output / 'version.json').write_text(json.dumps(manifest, indent=2) + '\n')
    receipt = {'schema': 1, 'artifact_id': artifact['id'], 'run_id': run['id'], 'sha': sha,
               'digest': artifact['digest'], 'expires_at': None if preserved_tag else artifact['expires_at']}
    if preserved_tag:
        receipt.update(storage='private-release', release_tag=preserved_tag)
    (output / 'deployment.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt

def load_source(artifact_id, token, dry_run):
    try:
        saved = load_preserved(artifact_id, token)
    except urllib.error.HTTPError as error:
        # Existing Actions-only reader tokens may still validate legacy deployments.
        # Production never bypasses the durable-release requirement.
        if not dry_run or error.code != 403:
            raise
        saved = None
    if saved:
        return saved
    if not dry_run:
        raise ValueError('Production requires a preserved private browser release; archive this exact artifact first')
    artifact = api(f'/actions/artifacts/{artifact_id}', token)
    run_id = artifact['workflow_run']['id']
    if not isinstance(run_id, int):
        raise ValueError('Invalid producer run ID')
    run = api(f'/actions/runs/{run_id}', token)
    validate_origin(artifact, run, dry_run)
    return artifact, run, download(artifact_id, token), None

def stage(artifact_id, token, dry_run, output, live=None, paired=False):
    if not re.fullmatch('[1-9][0-9]*', artifact_id):
        raise ValueError('Artifact ID must be numeric')
    artifact, run, data, tag = load_source(artifact_id, token, dry_run)
    if live is not None and any(live.get(k) != value for k, value in {
        'artifact_id': artifact['id'], 'sha': run['head_sha'], 'run_id': run['id'],
        'digest': artifact.get('digest')}.items()):
        raise ValueError('Live receipt disagrees with verified artifact')
    return unpack(data, artifact, run, output, dry_run, preserved_tag=tag, paired=paired)


def add_switchers(root, stable, nightly):
    template = Template(Path(__file__).with_name('rfl-switcher.html').read_text())
    paths = [root, root / 'nightly']
    manifests = [json.loads((path / 'version.json').read_bytes()) for path in paths]
    labels = [manifest.get('release_label', '') for manifest in manifests]
    if not all(re.fullmatch('[A-Za-z0-9_-]+', label) for label in labels):
        raise ValueError('Invalid browser release label')
    for path, manifest, label, receipt in zip(paths, manifests, labels, [stable, nightly]):
        marker = f'<small id="releaseLabel" class="small">{label}</small>'.encode()
        index = path / 'index.html'
        html = index.read_bytes()
        if html.count(marker) != 1:
            raise ValueError('Expected exactly one packaged release label')
        picker = template.substitute(stable=labels[0], nightly=labels[1],
                                     stable_selected=' selected' if path == root else '',
                                     nightly_selected='' if path == root else ' selected')
        html = html.replace(marker, picker.encode())
        index.write_bytes(html)
        # Preserve the verified source hash and describe the HTML actually served.
        receipt['source_index'] = manifest['files']['index.html']
        manifest['files']['index.html'] = {'size': len(html), 'sha256': hashlib.sha256(html).hexdigest()}
        (path / 'version.json').write_text(json.dumps(manifest, indent=2) + '\n')
    stable['nightly'] = nightly
    for path, receipt in zip(paths, [stable, nightly]):
        (path / 'deployment.json').write_text(json.dumps(receipt, indent=2) + '\n')


def assemble(artifact_id, token, dry_run, rotate, output):
    if artifact_id and not rotate:
        return stage(artifact_id, token, dry_run, output)
    live = json.loads(fetch(LIVE_RECEIPT + '?t=' + str(time.time_ns())))
    previous = live.get('nightly', live)
    # Replaying an existing handoff or validating a site push must never rotate.
    if not artifact_id or artifact_id == str(previous['artifact_id']):
        if 'nightly' not in live:
            return stage(str(live['artifact_id']), token, dry_run, output, live)
        default, current = live, previous
        artifact_id = str(current['artifact_id'])
    else:
        default, current = previous, None
    if not re.fullmatch('[1-9][0-9]*', artifact_id) or int(artifact_id) <= default['artifact_id']:
        raise ValueError('Nightly must be newer than the default release')
    # Both archives must pass production validation, even during a pair dry run.
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp) / 'rfl'
        # Read the requested channel from the verified new package only.
        # Replays must always preserve the pair in the live receipt.
        incoming = Path(tmp) / 'incoming'
        nightly = stage(artifact_id, token, False, incoming, current, paired=True)
        if current is None:
            keep_stable = json.loads((incoming / 'version.json').read_bytes()).get('nightly_only', False)
            if not isinstance(keep_stable, bool):
                raise ValueError('Invalid nightly_only setting')
            if keep_stable:
                default = live
        stable = stage(str(default['artifact_id']), token, False, root, default, paired=True)
        incoming.rename(root / 'nightly')
        add_switchers(root, stable, nightly)
        if output.exists():
            shutil.rmtree(output)
        root.rename(output)
    return stable


def main():
    dry_run = os.environ.get('RFL_DRY_RUN') == 'true'
    artifact_id = os.environ.get('RFL_ARTIFACT_ID', '')
    if not dry_run and not artifact_id:
        raise ValueError('Production requires an explicit release artifact ID')
    token = os.environ['RFL_ARTIFACTS_TOKEN']
    if not token:
        raise ValueError('Artifact reader token is not configured')
    rotate = os.environ.get('RFL_ROTATE_NIGHTLY') == 'true'
    receipt = assemble(artifact_id, token, dry_run, rotate, Path('_site/rfl'))
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    for channel, item in [('Default', receipt), ('Nightly', receipt.get('nightly'))]:
        if item:
            storage = item.get('release_tag') or f"Actions artifact expires {item['expires_at']}"
            message = f"RFL {channel} · `{item['sha']}` · artifact `{item['artifact_id']}` · `{storage}`"
            print(message)
            if summary:
                with open(summary, 'a') as out:
                    print(message, file=out)


if __name__ == '__main__':
    main()
