#!/usr/bin/env python3
"""Exercise the native Isabelle-exported checker through its public CLI."""

from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / 'build/iogos'


class CheckerTests(unittest.TestCase):
    def check(self, proof, status=0, word='correct', fuel=10000):
        run = subprocess.run([str(CHECKER), '--fuel', str(fuel), '-'],
                             input=proof, text=True, capture_output=True, timeout=30)
        self.assertEqual(run.returncode, status, run.stdout + run.stderr)
        self.assertEqual(run.stdout, {0: 'correct\n', 1: '', 2: 'incomplete\n'}[status])
        if status == 0:
            self.assertEqual(run.stderr, '')
        else:
            self.assertTrue(run.stderr.startswith('Error: '), run.stderr)
        if word:
            self.assertIn(word, run.stdout + run.stderr)
        return run

    def test_files(self):
        for path in sorted((ROOT / 'test/cpc').glob('*.cpc')):
            with self.subTest(path=path.name):
                run = subprocess.run([str(CHECKER), str(path)], text=True,
                                     capture_output=True, timeout=30)
                self.assertEqual((run.returncode, run.stdout), (0, 'correct\n'), run.stderr)

    def test_wrong_premise(self):
        proof = (ROOT / 'test/cpc/contradiction.cpc').read_text()
        self.check(proof.replace('(a b)', '(a a)'), 1, 'not a refutation')

    def test_reversed_premises(self):
        proof = (ROOT / 'test/cpc/contradiction.cpc').read_text()
        self.check(proof.replace('(a b)', '(b a)'), 1, 'not a refutation')

    def test_empty(self):
        self.check('; no contradiction\n', 1, 'not a refutation')

    def test_unclosed_scope(self):
        self.check('(assume-push a true) (assume-push b (not true)) '
                   '(step c :rule contra :premises (a b))', 1, 'not a refutation')

    def test_closed_scope_is_unavailable(self):
        self.check('(assume-push a true) (step-pop b :rule scope :premises (a)) '
                   '(step c :rule contra :premises (a b))', 1, 'out-of-scope')

    def test_budget_exhaustion(self):
        self.check((ROOT / 'test/cpc/contradiction.cpc').read_text(), 2, 'fuel exhausted', fuel=0)

    def test_checker_budget_exhaustion(self):
        self.check('; nothing to parse\n', 2, 'fuel exhausted; increase --fuel', fuel=0)

    def test_parser_budget_exhaustion(self):
        self.check('(assume a (and true false))', 2, 'fuel exhausted while reading terms', fuel=0)

    def test_incomplete_verdict_follows_diagnostic(self):
        run = subprocess.run([str(CHECKER), '--fuel', '0', '-'], input='', text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout,
                         'Error: fuel exhausted; increase --fuel\nincomplete\n')

    def test_unknown_rule(self):
        self.check('(step a :rule nonexistent)', 1, 'unknown CPC rule')

    def test_excluded_rules_are_rejected(self):
        # `trust` is declared `:sorry` in the signature and `beta-reduce` goes
        # with proof-level `lambda`; neither is compiled, so a proof using one
        # must be rejected rather than accepted. See Status in README.md.
        self.check('(declare-const p Bool) (assume a p) '
                   '(step b false :rule trust :premises (a) :args (false))',
                   1, 'unknown CPC rule trust')
        self.check('(assume a (= ((lambda ((x Bool)) x) true) true)) '
                   '(step b :rule beta-reduce '
                   ':args ((= ((lambda ((x Bool)) x) true) true)))',
                   1, 'unknown operator')

    def test_unknown_premise(self):
        self.check('(step a :rule symm :premises (missing))', 1, 'unknown or out-of-scope')

    def test_bad_syntax(self):
        for proof in ('(assume a true', ')', '(assume a "unclosed)',
                      '(step a :rule contra :rule contra)', '(step-pop a :rule scope)'):
            with self.subTest(proof=proof):
                self.check(proof, 1, None)

    def test_late_assumption(self):
        self.check('(assume-push a true) (assume b false)', 1, 'assumption after')

    def test_duplicate_identifier(self):
        self.check('(assume a true) (assume a false)', 1, 'duplicate active proof name')

    def test_quoted_identifier_and_wrapper(self):
        self.check('((declare-const |p with spaces| Bool) '
                   '(assume |first premise| |p with spaces|) '
                   '(assume b (not |p with spaces|)) '
                   '(step c false :rule contra :premises (|first premise| b)))')

    def test_let_and_macro(self):
        self.check('(declare-const p Bool) (define neg ((x Bool)) (not x)) '
                   '(assume a p) (assume b (let ((x p)) (neg x))) '
                   '(step c :rule contra :premises (a b))')

    def test_recursive_macro(self):
        self.check('(define loop ((x Bool)) (loop x)) (assume a (loop true))',
                   1, 'recursive macro')

    def test_simultaneous_let(self):
        self.check('(declare-const x Bool) (assume a x) '
                   '(assume b (let ((x false) (y x)) (not y))) '
                   '(step c :rule contra :premises (a b))')

    def test_let_shadows_old_bindings(self):
        self.check('(declare-fun f (Bool) Bool) '
                   '(assume a (let ((f false)) (f true)))', 1, 'local binding')

    def test_nary_conjunction(self):
        self.check('(declare-const p Bool) (declare-const q Bool) '
                   '(assume a (and p q)) (assume b (not q)) '
                   '(step c :rule and_elim :premises (a) :args (1)) '
                   '(step d :rule contra :premises (c b))')

    def test_literals(self):
        for term in ('42', '-3', '1.25', '5/4', '#b0101', '#x0f', '(_ bv5 4)',
                     '"a""b"', '"\\u{1F600}"'):
            with self.subTest(term=term):
                self.check(f'(assume a (= {term} {term})) '
                           f'(assume b (not (= {term} {term}))) '
                           '(step c :rule contra :premises (a b))')

    def test_malformed_literal(self):
        for term in ('1/0', '#b02', '#xgg', '"\\u{110000}"'):
            with self.subTest(term=term):
                self.check(f'(assume a (= {term} {term}))', 1, None)

    def test_arithmetic_evaluation(self):
        for expression, value in [('(- 3)', '-3'), ('(- 7 2)', '5'),
                                  ('(+ 2 3)', '5'), ('(* 3 4)', '12')]:
            with self.subTest(expression=expression):
                self.check(f'(assume a (not (= {expression} {value}))) '
                           f'(step b :rule evaluate :args ({expression})) '
                           '(step c :rule contra :premises (b a))')

    def test_incorrect_evaluation(self):
        self.check('(assume a (not (= (+ 2 3) 6))) '
                   '(step b (= (+ 2 3) 6) :rule evaluate :args ((+ 2 3))) '
                   '(step c false :rule contra :premises (b a))', 1, 'not a refutation')

    def test_string_evaluation(self):
        self.check('(assume a (not (= (str.len (str.++ "\\u{a}" "\\u{6f}rd")) 4))) '
                   '(step b :rule evaluate :args ((str.len (str.++ "\\u{a}" "\\u{6f}rd")))) '
                   '(step c :rule contra :premises (b a))')

    def test_datatype(self):
        self.check('(declare-datatypes ((List 0)) (((cons (head Int) (tail List)) (nil)))) '
                   '(declare-const x List) '
                   '(assume a (not (= ((_ is cons) x) ((_ is cons) x)))) '
                   '(step b :rule refl :args (((_ is cons) x))) '
                   '(step c :rule contra :premises (b a))')

    def test_mutual_datatypes(self):
        self.check('(declare-datatypes ((A 0) (B 0)) (((mkA (unA B))) ((mkB (unB A)) (nilB)))) '
                   '(declare-const x A) (assume a (not (= (unA x) (unA x)))) '
                   '(step b :rule refl :args ((unA x))) '
                   '(step c :rule contra :premises (b a))')

    def test_indexed_operator(self):
        self.check('(declare-const x (BitVec 4)) '
                   '(assume a (not (= ((_ extract 1 0) x) ((_ extract 1 0) x)))) '
                   '(step b :rule refl :args (((_ extract 1 0) x))) '
                   '(step c :rule contra :premises (b a))')

    def test_higher_order_application(self):
        self.check('(declare-fun f (Int Int) Int) '
                   '(assume a (not (= (_ (_ f 0) 1) (f 0 1)))) '
                   '(step b :rule refl :args ((f 0 1))) '
                   '(step c :rule contra :premises (b a))')

    def test_overloaded_symbols(self):
        self.check('(declare-sort A 0) (declare-sort B 0) '
                   '(declare-fun f (A) Bool) (declare-fun f (B) Bool) '
                   '(declare-const a A) (declare-const b B) '
                   '(assume p (and (f a) (f b))) (assume q (not (and (f a) (f b)))) '
                   '(step r :rule contra :premises (p q))')

    def test_shadowed_type(self):
        self.check('(declare-sort Type 0) (declare-const x Type) '
                   '(assume a (not (= x x))) (step b :rule refl :args (x)) '
                   '(step c :rule contra :premises (b a))')

    def test_missing_file(self):
        run = subprocess.run([str(CHECKER), '/no/such/iogos-proof.cpc'],
                             capture_output=True, text=True, timeout=10)
        self.assertEqual((run.returncode, run.stdout), (1, ''), run.stderr)
        self.assertTrue(run.stderr.startswith('Error: '), run.stderr)
        self.assertIn('/no/such/iogos-proof.cpc', run.stderr)

    def test_unreadable_file_names_the_path(self):
        # A directory opens and then fails on the first read, which is the one
        # way a read error arrives without a path already attached to it.
        for path in (ROOT / 'test/cpc', ROOT / 'test/cpc/..'):
            with self.subTest(path=str(path)):
                run = subprocess.run([str(CHECKER), str(path)],
                                     capture_output=True, text=True, timeout=10)
                self.assertEqual((run.returncode, run.stdout), (1, ''), run.stderr)
                self.assertTrue(run.stderr.startswith('Error: '), run.stderr)
                self.assertIn(str(path), run.stderr)

    def test_invalid_options(self):
        for args in ([], ['--unknown'], ['--fuel'], ['--fuel', '-1', '-'],
                     ['--fuel', 'abc', '-'], ['--fuel', '1.5', '-'], ['one', 'two']):
            with self.subTest(args=args):
                run = subprocess.run([str(CHECKER), *args], capture_output=True,
                                     text=True, timeout=10)
                self.assertEqual((run.returncode, run.stdout), (1, ''), run.stderr)
                self.assertIn('Error: ', run.stderr)

    def test_help(self):
        for flag in ('-h', '--help'):
            with self.subTest(flag=flag):
                run = subprocess.run([str(CHECKER), flag], capture_output=True,
                                     text=True, timeout=10)
                self.assertEqual((run.returncode, run.stderr), (0, ''), run.stdout)
                self.assertIn('0 correct, 1 error, 2 incomplete', run.stdout)


if __name__ == '__main__':
    unittest.main()
