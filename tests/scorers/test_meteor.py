# Copyright (c) Facebook, Inc. and its affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
#

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from . import VizSeqScorerTestCase
from vizseq.scorers.meteor import METEORScorer

REPO_ROOT = Path(__file__).resolve().parents[2]


class METEORScorerTestCase(VizSeqScorerTestCase):
    def test(self):
        return self._test_n_grams_based(METEORScorer, 0.9)


# Each check runs in a fresh interpreter (importing vizseq.scorers imports
# every scorer, METEOR included). Before vizseq is imported, NLTK is limited
# to a temporary data directory and nltk.download only records its calls, so
# nothing touches the network or the real NLTK data. Only public APIs are
# used: import, METEORScorer and score().
_PREAMBLE = (
    'import json, os, sys, zipfile\n'
    'import nltk\n'
    'nltk.data.path[:] = [sys.argv[1]]\n'
    'calls = []\n'
    'nltk.download = lambda *args, **kwargs: calls.append(args[0]) or False\n'
)
# Lets METEOR score without a real WordNet database.
_STUB_SYNSETS = 'nltk.corpus.wordnet.synsets = lambda *args, **kwargs: []\n'
# "sofa" matches neither exactly nor by stem, so METEOR looks it up in WordNet.
_SCORER = (
    'from vizseq.scorers.meteor import METEORScorer\n'
    'scorer = METEORScorer(n_workers=1)\n'
    'import_calls = list(calls)\n'
    'def score():\n'
    '    try:\n'
    "        hypothesis, references = ['a cat on the sofa'], [['a cat on the couch']]\n"
    '        return scorer.score(hypothesis, references).corpus_score\n'
    '    except LookupError:\n'
    "        return 'LookupError'\n"
)
_INSTALL_ZIP = (
    "os.makedirs(os.path.join(sys.argv[1], 'corpora'), exist_ok=True)\n"
    "with zipfile.ZipFile(os.path.join(sys.argv[1], 'corpora', 'wordnet.zip'), 'w') as zf:\n"
    "    zf.writestr('wordnet/', '')\n"
    "    zf.writestr('wordnet/fixture.txt', 'fixture')\n"
)


class METEORWordNetDownloadTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data_dir = Path(tmp.name)

    def _run(self, code):
        result = subprocess.run(
            [sys.executable, '-c', _PREAMBLE + code, str(self.data_dir)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_import_does_not_download_wordnet(self):
        calls = self._run('import vizseq.scorers\nprint(json.dumps(calls))\n')
        self.assertEqual(calls, [])

    def test_wordnet_installed_as_zip_is_not_downloaded(self):
        code = _INSTALL_ZIP + _STUB_SYNSETS + _SCORER
        calls, value = self._run(code + 'print(json.dumps([calls, score()]))\n')
        self.assertEqual(calls, [])
        self.assertIsInstance(value, float)

    def test_wordnet_installed_unzipped_is_not_downloaded(self):
        (self.data_dir / 'corpora' / 'wordnet').mkdir(parents=True)
        (self.data_dir / 'corpora' / 'wordnet' / 'fixture.txt').write_text('fixture')
        code = _STUB_SYNSETS + _SCORER
        calls, value = self._run(code + 'print(json.dumps([calls, score()]))\n')
        self.assertEqual(calls, [])
        self.assertIsInstance(value, float)

    def test_missing_wordnet_is_downloaded_once_when_meteor_is_used(self):
        code = _SCORER + 'scores = [score(), score()]\n'
        import_calls, calls, scores = self._run(
            code + 'print(json.dumps([import_calls, calls, scores]))\n'
        )
        self.assertEqual(import_calls, [])
        self.assertEqual(calls, ['wordnet'])
        self.assertEqual(scores, ['LookupError', 'LookupError'])

    def test_wordnet_installed_after_a_failed_download_is_used(self):
        code = _SCORER + 'first = score()\n' + _INSTALL_ZIP + _STUB_SYNSETS
        calls, first, second = self._run(code + 'print(json.dumps([calls, first, score()]))\n')
        self.assertEqual(calls, ['wordnet'])
        self.assertEqual(first, 'LookupError')
        self.assertIsInstance(second, float)
