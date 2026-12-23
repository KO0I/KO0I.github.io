from contextlib import chdir
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import receive_rfl as receiver
from test_receive_rfl import fixture


def release(number, handoff=True, extra=None, **metadata):
    label = f'Gestra-{number}-JS-WebGL2'
    html = f'<small id="releaseLabel" class="small">{label}</small>'
    files = {'index.html': html.encode(), 'app.js': label.encode(), **(extra or {})}
    data, artifact, run = fixture(files=files, release_label=label, site_handoff=handoff, **metadata)
    artifact['id'] = number
    return artifact, run, data, f'browser-artifact-{number}'


class ReleasePairTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name) / 'rfl'
        self.saved = {str(i): release(i) for i in (7, 8, 9)}
        self.enterContext(patch.object(receiver, 'load_preserved',
                                       side_effect=lambda key, token: self.saved[key]))
        self.live = receiver.assemble('7', 'token', False, False, self.output)
        self.enterContext(patch.object(receiver, 'fetch', side_effect=lambda url: json.dumps(self.live)))

    def deploy(self, key):
        return receiver.assemble(key, 'token', not key, bool(key), self.output)

    def test_single_to_pair_retry_push_and_next_pair(self):
        self.assertNotIn(b'<select', (self.output / 'index.html').read_bytes())
        self.live = self.deploy('8')
        self.assertEqual(self.live['artifact_id'], 7)
        self.assertEqual(self.live['nightly']['artifact_id'], 8)
        self.assertEqual(self.deploy('8'), self.live)
        self.assertEqual(self.deploy(''), self.live)
        self.live = self.deploy('9')
        self.assertEqual(self.live['artifact_id'], 8)
        self.assertEqual(self.live['nightly']['artifact_id'], 9)
        for path, number, selected, receipt in [
            (self.output, 8, '/rfl/', self.live),
            (self.output / 'nightly', 9, '/rfl/nightly/', self.live['nightly']),
        ]:
            html = (path / 'index.html').read_bytes()
            self.assertIn(b'Stable \xc2\xb7 Gestra-8-JS-WebGL2', html)
            self.assertIn(b'Nightly \xc2\xb7 Gestra-9-JS-WebGL2', html)
            self.assertIn(f'value="{selected}" selected'.encode(), html)
            self.assertEqual(html.count(b' selected>'), 1)
            self.assertEqual((path / 'app.js').read_text(), f'Gestra-{number}-JS-WebGL2')
            self.assertEqual(json.loads((path / 'deployment.json').read_bytes()), receipt)
            manifest = json.loads((path / 'version.json').read_bytes())
            self.assertEqual(manifest['files']['index.html'],
                             {'sha256': hashlib.sha256(html).hexdigest(), 'size': len(html)})
            self.assertNotEqual(receipt['source_index'], manifest['files']['index.html'])
        self.assertFalse((self.output / 'nightly/nightly').exists())

    def test_nightly_only_preserves_stable_and_normal_rotation_resumes(self):
        self.live = self.deploy('8')
        self.saved['9'] = release(9, nightly_only=True)
        self.live = self.deploy('9')
        self.assertEqual(self.live['artifact_id'], 7)
        self.assertEqual(self.live['nightly']['artifact_id'], 9)
        self.assertEqual(self.deploy('9'), self.live)
        self.assertEqual(self.deploy(''), self.live)
        with self.assertRaisesRegex(ValueError, 'newer'):
            self.deploy('8')
        self.saved['10'] = release(10, nightly_only=False)
        self.live = self.deploy('10')
        self.assertEqual(self.live['artifact_id'], 9)
        self.assertEqual(self.live['nightly']['artifact_id'], 10)

    def test_invalid_nightly_mode_fails_before_replacing_site(self):
        self.live = self.deploy('8')
        self.saved['9'] = release(9, nightly_only='false')
        with self.assertRaisesRegex(ValueError, 'nightly_only'):
            self.deploy('9')
        self.assertEqual(json.loads((self.output / 'deployment.json').read_bytes()), self.live)

    def test_reject_stale_dispatch_and_inconsistent_live_receipt(self):
        self.live = self.deploy('8')
        with self.assertRaisesRegex(ValueError, 'newer'):
            self.deploy('7')
        self.live['nightly']['digest'] = 'sha256:' + '0' * 64
        with self.assertRaisesRegex(ValueError, 'disagrees'):
            self.deploy('9')

    def test_pair_failure_leaves_existing_site_intact(self):
        before = (self.output / 'index.html').read_bytes()
        for bad in [None, release(8, handoff=False), release(8, extra={'nightly/app.js': b'bad'}),
                    release(8, extra={'index.html': b'no label'})]:
            self.saved['8'] = bad
            with self.assertRaises(ValueError):
                receiver.assemble('8', 'token', True, True, self.output)
            self.assertEqual((self.output / 'index.html').read_bytes(), before)
            self.assertFalse((self.output / 'nightly').exists())
        self.saved['7'] = release(7, handoff=False)
        self.live['digest'] = self.saved['7'][0]['digest']
        self.saved['8'] = release(8)
        with self.assertRaisesRegex(ValueError, 'Pages releases'):
            self.deploy('8')

    def test_workflow_rotation_and_explicit_single_build_recovery(self):
        with patch.dict('os.environ', {'RFL_ARTIFACTS_TOKEN': 'test', 'RFL_ARTIFACT_ID': '8',
                                       'RFL_DRY_RUN': 'false', 'RFL_ROTATE_NIGHTLY': 'true'}, clear=True), \
             chdir(self.output.parent):
            receiver.main()
        self.output = self.output.parent / '_site/rfl'
        self.assertTrue((self.output / 'nightly/index.html').is_file())
        with patch.object(receiver, 'fetch', side_effect=AssertionError('Unexpected live lookup')):
            receiver.assemble('7', 'token', False, False, self.output)
        self.assertFalse((self.output / 'nightly').exists())
        self.assertNotIn(b'<select', (self.output / 'index.html').read_bytes())
