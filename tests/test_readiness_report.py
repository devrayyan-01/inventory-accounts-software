import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).parents[1] / 'scripts/readiness_report.py'
spec = importlib.util.spec_from_file_location('readiness_report', path)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


class ReadinessReportTests(unittest.TestCase):
    def test_unverified_checks_reduce_readiness_but_not_tested_pass_rate(self):
        score = report.score_checks([{'status': s, 'weight': 1} for s in ['pass', 'fail', 'blocked', 'untested']])
        self.assertEqual(score, {'readiness': 25.0, 'tested_pass_rate': 50.0, 'coverage': 50.0, 'applicable': 4, 'tested': 2})

    def test_exclusions_require_a_reason_and_do_not_enter_denominator(self):
        with self.assertRaises(ValueError):
            report.score_checks([{'status': 'excluded'}])
        self.assertEqual(report.score_checks([{'status': 'excluded', 'reason': 'Payroll deferred by owner'}])['readiness'], None)

    def test_invalid_status_or_weight_is_rejected(self):
        for row in [{'status': 'almost'}, {'status': 'pass', 'weight': 0}, {'status': 'pass', 'weight': float('nan')}]:
            with self.assertRaises(ValueError):
                report.score_checks([row])

    def test_failure_of_release_gate_prevents_ready_verdict(self):
        self.assertFalse(report.release_ready([{'status': 'pass'}, {'status': 'untested', 'release_gate': True}]))
        self.assertFalse(report.release_ready([]))

    def test_report_does_not_execute_untrusted_evidence_text(self):
        html = report.render({'title': '</script><img src=x onerror=alert(1)>', 'checks': [], 'users': {}, 'limitations': []})
        self.assertNotIn('<img src=x', html)
        self.assertIn('Not cleared for production', html)

    def test_observations_are_visible_but_do_not_inflate_scores(self):
        page = report.render({'checks': [], 'observations': [{'id': 'detail-1', 'status': 'pass', 'action': 'Opened a page'}]})
        self.assertIn('Opened a page', page)
        self.assertIn('0<span', page)

    def test_unknown_category_and_duplicate_ids_are_rejected(self):
        for rows in [[{'id': 'a', 'status': 'pass', 'category': 'Mistyped category'}],
                     [{'id': 'a', 'status': 'pass', 'category': 'Functionality'}] * 2]:
            with self.assertRaises(ValueError):
                report.render({'checks': rows})

    def test_missing_categories_cannot_claim_local_checks_complete(self):
        page = report.render({'checks': [{'id': 'only-one', 'status': 'pass', 'category': 'Functionality'}]})
        self.assertIn('Not cleared for production', page)


if __name__ == '__main__':
    unittest.main()
