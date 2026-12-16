import unittest
from itertools import combinations

from scripts.benchmark_matching import candidate_scores, choose_threshold, paired_change, similarity


class DiagnosticsTest(unittest.TestCase):
    def test_index_preserves_exact_matches_including_ties(self):
        titles = [frozenset(group) for n in range(6) for group in combinations("abcde", n)]
        catalog = dict(enumerate(titles))
        for cutoff in (0.2, 0.5, 2/3, 1):
            expected = {(i, j): similarity(a, b) for i, a in catalog.items()
                        for j, b in catalog.items() if similarity(a, b) >= cutoff}
            actual = {(i, j): score for i, j, score in candidate_scores(catalog, catalog, cutoff)
                      if score >= cutoff}
            self.assertEqual(expected, actual)

    def test_threshold_groups_equal_scores(self):
        self.assertEqual(choose_threshold([(True, 1), (False, .5), (True, .5), (False, .5)]), 1)

    def test_sign_test_omits_ties(self):
        self.assertEqual(paired_change([1, 1, 1, -1] + [0] * 16)["exact_two_sided_p"], .625)
        self.assertEqual(paired_change([0, 0])["exact_two_sided_p"], 1)
