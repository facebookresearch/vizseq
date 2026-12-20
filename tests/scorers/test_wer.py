# Copyright (c) Facebook, Inc. and its affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
#

import unittest

from . import VizSeqScorerTestCase
from vizseq.scorers.wer import WERScorer


class WERScorerTestCase(VizSeqScorerTestCase):
    def test(self):
        return self._test_n_grams_based(WERScorer, 0.9)


class GroupWERTestCase(unittest.TestCase):
    def test_group_wer_uses_group_reference_length(self):
        score = WERScorer(corpus_level=True, n_workers=1).score(
            hypothesis=['wrong', 'two three four'],
            references=[['one', 'two three four']],
            tags=[['short'], ['long']],
        )
        self.assertEqual(score.group_scores, {'short': 100.0, 'long': 0.0})
        self.assertEqual(score.corpus_score, 25.0)
