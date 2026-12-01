import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('skillopt_cycle', Path(__file__).parents[1] / 'scripts/skillopt_cycle.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class AdoptionTests(unittest.TestCase):
    def test_identity_and_shared_contract_cannot_disappear(self):
        before = 'name: example\ndescription: Example\nreferences/contract.md\n'
        m.candidate_ok(before, before + 'Use shared evolution rules.\n')
        with self.assertRaises(ValueError):
            m.candidate_ok(before, before.replace('name: example', 'name: other'))
        with self.assertRaises(ValueError):
            m.candidate_ok(before, before.replace('references/contract.md', ''))

    def test_repeated_rules_and_unbounded_growth_are_rejected(self):
        before = 'name: example\ndescription: Example\nreferences/contract.md\n'
        with self.assertRaises(ValueError):
            m.candidate_ok(before, before + ('Do not duplicate the same semantic rule.\n' * 2))
        with self.assertRaises(ValueError):
            m.candidate_ok(before, before + 'x' * 2000)

    def test_final_test_must_be_present_and_complete(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'evidence.jsonl'
            p.write_text('{}\n')
            with self.assertRaises(ValueError):
                m.test_measure(d, 1)
            row = dict(stage='test', event='held_out_score', n_test=1, hard=1.0, soft=1.0)
            p.write_text(json.dumps(row) + '\n')
            self.assertEqual(1.0, m.test_measure(d, 1)['hard'])
            with self.assertRaises(ValueError):
                m.test_measure(d, 2)

    def test_budget_rejection_finishes_without_calling_upstream_adopt(self):
        before = 'name: example\ndescription: Example\nreferences/contract.md\n'
        with tempfile.TemporaryDirectory() as d:
            proposed = Path(d) / 'proposed_SKILL.md'
            proposed.write_text(before + 'x' * 2000)
            def forbidden_adopt(*args, **kwargs):
                self.fail('Budget-rejected proposal reached adoption')
            adopted, reason = m.bounded_adopt(before, proposed, d, None, forbidden_adopt)
            self.assertEqual([], adopted)
            self.assertIn('budget', reason)
            self.assertEqual(before + 'x' * 2000, proposed.read_text())


    def test_failed_final_after_gate_gain_keeps_result_and_does_not_adopt(self):
        before = 'name: example\ndescription: Example\nreferences/contract.md\n'
        with tempfile.TemporaryDirectory() as d:
            proposed = Path(d) / 'proposed_SKILL.md'
            proposed.write_text(before)
            measured = dict(n_test=1, hard=0.0, soft=0.75)
            def forbidden_adopt(*args, **kwargs):
                self.fail('Final-test-rejected proposal reached adoption')
            adopted, reason = m.final_test_adopt(before, proposed, d, None, forbidden_adopt, measured)
            self.assertEqual([], adopted)
            self.assertIn('final test', reason)
            self.assertEqual(dict(n_test=1, hard=0.0, soft=0.75), measured)
            self.assertEqual(before, proposed.read_text())

    def test_passing_final_continues_through_bounded_upstream_adopt(self):
        before = 'name: example\ndescription: Example\nreferences/contract.md\n'
        with tempfile.TemporaryDirectory() as d:
            proposed = Path(d) / 'proposed_SKILL.md'
            proposed.write_text(before)
            called = []
            def real_boundary(stage, cfg):
                called.append((stage, cfg))
                return ['upstream-receipt']
            adopted, reason = m.final_test_adopt(before, proposed, d, None, real_boundary, dict(hard=1.0, soft=1.0))
            self.assertEqual(['upstream-receipt'], adopted)
            self.assertIsNone(reason)
            self.assertEqual([(d, None)], called)

    def test_other_adoption_errors_are_not_swallowed(self):
        before = 'name: example\ndescription: Example\nreferences/contract.md\n'
        with tempfile.TemporaryDirectory() as d:
            proposed = Path(d) / 'proposed_SKILL.md'
            proposed.write_text(before)
            def broken_adopt(*args, **kwargs):
                raise RuntimeError('real upstream error')
            with self.assertRaisesRegex(RuntimeError, 'real upstream error'):
                m.final_test_adopt(before, proposed, d, None, broken_adopt, dict(hard=1.0, soft=1.0))


if __name__ == '__main__':
    unittest.main()
