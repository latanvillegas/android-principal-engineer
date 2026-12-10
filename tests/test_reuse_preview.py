import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import reuse_preview


class PreviewReuseTests(unittest.TestCase):
    def test_exact_run_and_active_duplicate(self):
        commit = 'a' * 40
        run = dict(head_sha=commit, head_branch='dev', head_repository={'full_name': 'org/app'},
                   path=reuse_preview.WORKFLOW, event='workflow_dispatch', status='in_progress',
                   display_title=f'Branch test release APK · dev · {commit}', id=2)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'app-release.apk'
            for change, expected in [({}, 'WAIT'), ({'head_branch': 'feature'}, 'BUILD_CANDIDATE'),
                                     ({'display_title': 'debug'}, 'BUILD_CANDIDATE'),
                                     ({'head_repository': {'full_name': 'fork/app'}}, 'BUILD_CANDIDATE')]:
                data = {'total_count': 1, 'workflow_runs': [dict(run, **change)]}
                with patch.object(reuse_preview.engine, 'gh_api', return_value=data):
                    result = reuse_preview.reuse('org/app', commit, 'b'*64, 'org.app.preview', folder, output)
                self.assertEqual(result['decision'], expected)
                self.assertFalse(output.exists())
