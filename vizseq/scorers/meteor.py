# Copyright (c) Facebook, Inc. and its affiliates.
# All rights reserved.
#
# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.
#

from typing import List, Optional, Dict

from nltk.translate.meteor_score import meteor_score
import nltk

from vizseq.scorers import register_scorer, VizSeqScorer, VizSeqScore


# Where NLTK's corpus loader looks for WordNet: an unzipped directory, or the
# zip file that nltk.download('wordnet') installs.
_WORDNET_RESOURCES = ('corpora/wordnet', 'corpora/wordnet.zip/wordnet/')
_wordnet_download_attempted = False


def _wordnet_installed() -> bool:
    for resource in _WORDNET_RESOURCES:
        try:
            nltk.data.find(resource)
            return True
        except LookupError:
            pass
    return False


def _ensure_wordnet() -> bool:
    """Download WordNet, which METEOR needs, if it is not installed.

    Called when METEOR is used rather than at import time (importing vizseq
    loads every scorer). The download is tried at most once per process, so
    a failed download is not retried on every score() call; METEOR then
    raises NLTK's LookupError for the missing resource. Returns whether
    WordNet is installed or the download succeeded.
    """
    global _wordnet_download_attempted
    if _wordnet_installed():
        return True
    if _wordnet_download_attempted:
        return False
    _wordnet_download_attempted = True
    return bool(nltk.download('wordnet', quiet=True))


def _get_sent_meteor(
    hypothesis: List[str], references: List[List[str]], extra_args: Optional[Dict[str, str]] = None
) -> List[float]:
    joined_references = list(zip(*references))
    return [
        meteor_score([rr.split() for rr in r], h.split())
        for r, h in zip(joined_references, hypothesis)
    ]


@register_scorer('meteor', 'METEOR')
class METEORScorer(VizSeqScorer):
    def score(
        self,
        hypothesis: List[str],
        references: List[List[str]],
        tags: Optional[List[List[str]]] = None,
    ) -> VizSeqScore:
        _ensure_wordnet()
        return self._score_multiprocess_averaged(
            hypothesis, references, tags, sent_score_func=_get_sent_meteor
        )
