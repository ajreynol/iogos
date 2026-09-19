#!/usr/bin/env python3
"""Bind the recorded CPC syntax to this checkout's generated constructors."""

import argparse
import json
from pathlib import Path
import re


def generate(checker, syntax, exported):
    aliases = dict(re.findall(
        r'abbreviation (\w+) where\s+"\1 \\<equiv> ([^"\n]+)"', checker))
    declared = set(re.findall(r'\b(?:UserOp\w*|CRule\w*)\b', checker))
    native_names = set(re.findall(r'\b(?:UserOp\w*|CRule\w*)\b', exported))

    def native(name):
        if name in native_names:
            return name
        # Isabelle's ML serializer collapses repeated underscores. Refuse an
        # ambiguous mapping instead of guessing a collision suffix.
        normalized = re.sub('_+', '_', name)
        candidates = [n for n in declared - aliases.keys()
                      if re.sub('_+', '_', n) == normalized]
        if candidates == [name] and normalized in native_names:
            return normalized
        raise ValueError(f"cannot bind checker constructor to exported ML: {name}")

    def expand(expression):
        def replace(match):
            name = match[0]
            if name not in declared:
                raise ValueError(f"syntax names a missing checker constructor: {name}")
            return "(" + expand(aliases[name]) + ")" if name in aliases else native(name)
        return re.sub(r'\b(?:UserOp\w*|CRule\w*)\b', replace, expression)

    rows = []
    for entry in syntax['operators']:
        arity = entry['arity']
        if arity == 'exact':
            arity = f"Exact {entry['arguments']}"
        else:
            arity = {'leftAssoc': 'Left', 'rightAssoc': 'Right',
                     'rightAssocNil': 'RightNil', 'chainable': 'Chain',
                     'argList': 'ArgList'}[arity]
        pattern = '[' + ', '.join(f'x{i + 1}' for i in range(entry['indices'])) + ']'
        head = expand(entry['head'])
        rows.append(f"  ({json.dumps(entry['name'])}, {entry['indices']}, {arity},\n"
                    f"    fn {pattern} => {head} | _ => raise Fail \"operator indices\")")
    rules = [f"  ({json.dumps(e['name'])}, {expand(e['constructor'])})"
             for e in syntax['rules']]
    return ("(* Generated from syntax.json and Cpc_Checker.thy. *)\n"
            "structure CpcSyntax = struct\nopen CPC;\n"
            "datatype arity = Exact of Int.int | Left | Right | RightNil | Chain | ArgList;\n"
            "val operators = [\n" + ',\n'.join(rows) + "\n];\n"
            "val rules = [\n" + ',\n'.join(rules) + "\n];\nend;\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    generated = generate((here.parent / 'Cpc_Checker.thy').read_text(),
                         json.loads((here / 'syntax.json').read_text()),
                         (args.output.parent / 'cpc.ML').read_text())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(generated)


if __name__ == '__main__':
    main()
