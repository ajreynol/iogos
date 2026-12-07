#!/usr/bin/env python3
"""Generation and installation regressions; no Isabelle installation required."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent / "generator"
spec = importlib.util.spec_from_file_location("iogos_generate", ROOT / "scripts/generate.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def canonical(text):
    """Alpha-rename only compiler-created tmpN/patN locals, per declaration.

    Preserve repeated occurrences, variable kinds, constants, rule names,
    constructors, expressions and declaration order.
    """
    parts = re.split(r"(?=^(?:primrec|abbreviation|definition|lemma|datatype|fun) )",
                     text.removeprefix(generator.BANNER), flags=re.M)
    for i, part in enumerate(parts):
        names = {}

        def rename(match):
            name = match[0]
            if name not in names:
                names[name] = f"{match[1]}_{len(names)}"
            return names[name]

        parts[i] = re.sub(r"\b(tmp|pat)\d+\b", rename, part)
    return "".join(parts)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_legacy_comparison():
    baseline = json.loads((HERE / "legacy.json").read_text())
    checker = canonical((ROOT / "Cpc/Cpc_Checker.thy").read_text())
    updated = baseline["updated_native_programs"]
    # Work with declaration blocks directly to retain the complete equations.
    blocks = re.findall(r"^primrec (\w+) .*?(?=\n\n|\Z)", checker, flags=re.M | re.S)
    assert len(blocks) == baseline["programs"]
    for name, hashes in updated.items():
        block = re.search(rf"^primrec {name} .*?(?=\n\n|\Z)", checker, re.M | re.S)[0]
        assert digest(block.encode()) == hashes["pinned"], name
        checker = checker.replace(block, f"NATIVE_UPDATE {name}\n")
    assert digest(checker.encode()) == baseline["checker_except_native_updates"], \
        "Checker differs from the archived generator outside the four documented native updates"
    for name, expected in baseline["files"].items():
        data = (ROOT / "Cpc" / name).read_text().removeprefix(generator.BANNER).encode()
        assert digest(data) == expected, name
    print(f"Legacy comparison: {baseline['programs'] - len(updated)} programs unchanged; "
          f"{len(updated)} documented upstream native fixes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ethos-dir", type=Path)
    parser.add_argument("--build-dir", type=Path, default=ROOT / "build/generator")
    args = parser.parse_args()
    ethos = args.ethos_dir.resolve() if args.ethos_dir else generator.dependency()
    build = args.build_dir.resolve()
    verify_legacy_comparison()
    with tempfile.TemporaryDirectory(prefix="iogos generator ") as temp:
        temp = Path(temp)
        signature = temp / "isabelle.eo"
        signature.write_text((HERE / "isabelle.eo").read_text().replace(
            "$ETHOS_TESTS$", str(ethos / "tests")))
        dest = temp / "generated session"
        dest.mkdir()
        handwritten = dest / "Soundness/Handwritten.thy"
        handwritten.parent.mkdir()
        handwritten.write_text("handwritten proof placeholder\n")
        runtime = dest / "Runtime/Runtime_Export.thy"
        runtime.parent.mkdir()
        runtime.write_text("handwritten runtime export\n")
        base = [str(ROOT / "scripts/install.sh"), "--ethos-dir", str(ethos),
                "--build-dir", str(build), "--no-build", "--signature", str(signature),
                "--output-dir", str(dest), "--calc-name", "EocTest"]
        rules = ["contra", "and_intro", "truth", "selection", "zero", "diverge", "lazy",
                 "scope", "distinct_names", "indexed_rule", "native_arith", "native_compare",
                 "native_strings", "native_extract", "native_convert", "native_bits",
                 "mutual_rule", "arith-elim-int-gt", "arith_elim_int_gt",
                 "arith_elim_int_gt_2", "checker_is_refutation", "parameter_names",
                 "operator_names", "conjunction", "negate", "negative_constant",
                 "string_constant", "chained", "gather"]

        def run(extra=(), success=True):
            result = subprocess.run([*base, *extra], cwd=temp, capture_output=True,
                                    text=True, timeout=60)
            assert (result.returncode == 0) == success, result.stdout + result.stderr
            return result

        run(["--rules", *rules])
        checker = (dest / "EocTest_Checker.thy").read_text()
        spec = (dest / "EocTest_Spec.thy").read_text()
        syntax = json.loads((dest / "Runtime/syntax.json").read_text())
        ops = {entry["name"]: entry for entry in syntax["operators"]}
        assert ops["conjunction"]["arity"] == ops["and"]["arity"] == "right-assoc-nil"
        assert ops["conjunction"]["head"] == ops["and"]["head"]
        assert ops["indexed"]["indices"] == 1
        assert ops["chained"]["connector"] == ops["gather"]["connector"] == "or"
        assert ops["a b"]["head"] != ops["a_x20b"]["head"]
        assert "negate" in {entry["name"] for entry in syntax["definitions"]}
        assert "contra" in {entry["name"] for entry in syntax["rules"]}
        for name in ("arith_elim_int_gt", "arith_elim_int_gt_2",
                     "arith_elim_int_gt_2_2", "and_intro", "parameter_names"):
            assert f"primrec p_{name} ::" in checker, name
            assert f"definition obligation_{name} where" in spec, name
        names = re.findall(r"^(?:primrec|abbreviation) (p_\w+) ", checker, re.M)
        assert len(names) == len(set(names)), "duplicate program names"
        symbol = r"\b(?:p_|Term_Op_|CRule_|CCmd_|UserOp\d*_Op_)\w+"
        referenced = set(re.findall(symbol, (HERE / "isabelle_smoke.thy").read_text()))
        assert referenced <= set(re.findall(symbol, checker))
        assert "(p_checker_is_refutation_2 fuel assumptions commands = Some True)" in checker
        reader = (dest / "Runtime/Parser.ML").read_text()
        assert "$TYPEOF$" not in reader and "$NIL$" not in reader
        assert not re.search(r"\b(?:sorry|oops|axiomatization)\b", checker + spec)

        def snapshot():
            return {p.relative_to(dest): (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in dest.rglob("*") if p.is_file()}

        before = snapshot()
        run(["--check", "--rules", *rules])
        assert snapshot() == before, "--check wrote to the installation"
        run(["--rules", *rules])
        assert {p: data for p, (data, _) in snapshot().items()} == \
               {p: data for p, (data, _) in before.items()}, "regeneration was not deterministic"
        signature.write_text('(declare-const Int Type)\n(declare-consts <numeral> Int)\n'
                             '(declare-rule hash_rule ((x Bool)) :args (x)\n'
                             '  :conclusion (eo::eq (eo::hash x) 0))\n')
        before = snapshot()
        failed = run(success=False)
        assert "unsupported native thash" in failed.stderr, failed.stderr
        assert snapshot() == before, "failed generation changed the installation"
        # A stale artifact must be reported and left untouched by --check.
        signature.write_text((HERE / "isabelle.eo").read_text().replace(
            "$ETHOS_TESTS$", str(ethos / "tests")))
        (dest / "EocTest_Spec.thy").write_text("stale\n")
        before = snapshot()
        failed = run(["--check", "--rules", *rules], success=False)
        assert "EocTest_Spec.thy" in failed.stdout
        assert snapshot() == before
        assert handwritten.read_text() == "handwritten proof placeholder\n"
        assert runtime.read_text() == "handwritten runtime export\n"
    print("Generation, metadata, naming, deterministic output and failure isolation passed.")


if __name__ == "__main__":
    main()
