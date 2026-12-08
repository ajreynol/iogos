# iogos

> [!WARNING]
> **THIS IS AN EXPERIMENTAL REPOSITORY, AND IT IS NOT FOR USE.**
>
> It is a research scaffold and one person's working tree. Nothing here is
> released, supported, stable or reviewed. There is **no soundness proof**;
> the checker it holds is **generated and unverified**; names and interfaces
> change without notice, and the generated files are replaced on every
> install. **Nothing in this tree should be relied on to establish that
> any proof is correct.** See [Status](#status) for what is and is not here.

## An Isabelle/HOL Proof Checker for SMT

iogos is the Isabelle/HOL counterpart of
[Logos](https://github.com/cvc5/logos), the SMT proof checker
written in Lean. It holds an executable proof checker for the Cooperating Proof
Calculus (CPC), together with the soundness scaffolding that a proof
development about that checker starts from.

The checker is not written by hand. It is compiled from the definition of CPC
written in *Eunoia*, the logical framework of the proof checker
[Ethos](https://github.com/cvc5/ethos), in which proof calculi are defined as
*signatures*. CPC is the signature cvc5 emits its proofs in, maintained at
https://github.com/cvc5/cvc5/blob/main/proofs/eo/cpc/Cpc.eo. The compilation is
performed by the Eunoia compiler and the `isabelle-meta` backend owned by this
repository in [`plugins/isabelle_meta/`](plugins/isabelle_meta/). The build uses
a pinned Ethos mainline revision for the compiler front end; no development
branch or external Isabelle backend is needed. The compiler and CPC input pins
are recorded in [`generator/inputs.json`](generator/inputs.json).

**This repository is currently scaffolding.** The generated checker and
obligations are committed in `Cpc/`; the handwritten soundness development in
`Cpc/Soundness/` is still a placeholder.

## Status

The Isabelle backend is at its initial stage. This repository generates:

- an executable checker for the compiled CPC rules, `Cpc_Checker.thy`;
- one proof obligation per compiled rule plus a soundness predicate, `Cpc_Spec.thy`;
- the reader that turns a CPC proof file into the checker's input, in
  `Cpc/Runtime/`.

The committed output, measured 2026-12-08:

| | |
| --- | --- |
| `Cpc_Checker.thy` | 2.2 MB, 9,583 lines, one theory |
| datatypes | 47 |
| `primrec` declarations | 1,083, including ordering keys and mutual-recursion groups |
| proof rules | 616 |
| lemmas in the checker | 1 |
| `Cpc_Spec.thy` | 616 obligations, 1 lemma |
| `sorry` / `oops` / `axiomatization` | none |

**616 of the pinned CPC signature's 618 rules are compiled, and the two that
are not are excluded deliberately.** `trust` is declared `:sorry` — it concludes
anything. `beta-reduce` goes with proof-level `lambda`, which this repository's
[`Cpc.eos`](generator/defs/Cpc.eos) excludes. These exclusions are carried forward
from the previous generated checker. A proof using either rule is **rejected**,
reported as an unknown rule or an unknown operator. Measured 2026-12-07 against
the committed CPC snapshot; see [generation and migration checks](docs/generation.md).

What is *not* here, and is future work:

- **no soundness proof.** `Cpc_Spec` states obligations against a supplied
  interpretation; it does not discharge them and does not assert that the
  checker is sound.
- **no installed SMT-LIB model semantics.** Logos has SMT-LIB model semantics. The
  backend's experimental model emitter is preserved in the port, but the
  installer generates only the checker and its obligations. No model is
  installed for the obligations to be stated against.
- **no cut-down `CpcMini`-style session** for developing proofs against.

The command-line reader and runner live in `Cpc/Runtime/`. They accept CPC
s-expression proofs and execute Standard ML exported from `Cpc_Checker.thy`.
The reader is generated from the signature and installed with the calculus; the
command-line front end around it is written here. Both are **unverified**: the
checker's acceptance is what Isabelle exported, and nothing proves that what
the reader built is the proof the file described. `test/checker.py` exercises
the executable's acceptance, rejection, input errors and fuel exhaustion.

## Requirements

- **Isabelle2025-2**, the version targeted by the build scripts and CI, to
  build the committed theories. Generation and installation do not require
  Isabelle.
- **Python 3.9+, CMake 3.12+, a C++17 compiler and the GMP development library**,
  to regenerate the calculus. The installer fetches the pinned Ethos source
  automatically; an existing source tree can also be supplied. See
  [Receiving a generated calculus](#receiving-a-generated-calculus).
- **Python 3, `g++`, and the GMP development library**, to build the executable.
  Poly/ML is included in the Isabelle distribution. Ethos and Lean are not
  needed to build the committed checker.

The scripts find Isabelle through `$ISABELLE`, then `isabelle` on `PATH`, then
`~/isabelle/bin/isabelle`.

For generation and its tests on Ubuntu/Debian, without installing Isabelle:

```bash
sudo apt-get install python3 cmake g++ libgmp-dev
scripts/install.sh --check
python3 test/generator.py
```

Building the command-line executable also requires Isabelle. To install the
version the scripts target:

```bash
sudo apt-get install python3 g++ libgmp-dev curl
curl -fL https://isabelle.in.tum.de/website-Isabelle2025-2/dist/Isabelle2025-2_linux.tar.gz -o /tmp/Isabelle2025-2_linux.tar.gz
mkdir -p "$HOME/opt"
tar -xzf /tmp/Isabelle2025-2_linux.tar.gz -C "$HOME/opt"
export ISABELLE="$HOME/opt/Isabelle2025-2/bin/isabelle"
```

Then run the build commands below from this checkout.

## Building

Build the command-line checker:

```bash
scripts/build-checker.sh
build/iogos test/cpc/contradiction.cpc
python3 test/checker.py
```

The build compiles the generated `Cpc` session, exports its checker through
`Cpc_Runtime`, and links `build/iogos` with Isabelle's bundled Poly/ML. Generated
code, session exports and the executable belong in the ignored `build/`
directory. A successful build replaces the executable; a failed build leaves
the previous executable in place. The native core is cached by the exported
source and Poly/ML binary hashes, so changes to the reader only rebuild the
frontend.

The export uses `Cpc/Runtime/Compact_Cases.ML` to combine disjoint failure
patterns before ML serialization. This avoids enumerating every unsuccessful
constructor combination. Its finite-model regression checks run during the
export; the generated CPC definitions are unchanged.

The build measurements and executable tests in the next two paragraphs are
historical, from before the 2026-12-07 generator migration. That migration
verified generated output without rebuilding the theories or executable with
Isabelle; see [generation checks](docs/generation.md#migration-comparison-2026-12-07).

The first full `Cpc` build on the development machine took about 14 minutes
with one build job and two ML threads. `/usr/bin/time` reported a maximum
resident set size of approximately 7.4 GiB. Later builds reuse the session
image. `scripts/build-checker.sh` uses those job and thread limits by default;
extra arguments are passed to `isabelle build`.

The runtime export took another five minutes. Compacting the failure patterns
reduced the exported ML from 106 MiB to 4 MiB; the resulting executable is
about 6 MiB. A rebuild with both caches populated took four seconds. The
previous generated executable passed all 37 local regression tests, and on
2026-09-20 it passed all 14 s-expression CPC examples in a local Logos checkout.

To build all registered Isabelle sessions, including the soundness placeholder:

```bash
scripts/build.sh
```

That is `isabelle build -D .` over every session this tree registers in
`ROOTS`, and any extra arguments are passed through to `isabelle build`:

```bash
scripts/build.sh -j 2 -o threads=2
```

Building the full CPC session is substantial; bounding the job and thread
counts is worthwhile on a machine with limited memory.

## Running the executable

```bash
build/iogos proof.cpc
build/iogos --fuel 20000 proof.cpc
cat proof.cpc | build/iogos -
```

The default fuel is 10000. The executable reports:

| Outcome | stdout | stderr | Exit status |
| --- | --- | --- | --- |
| Checked refutation | `correct` | empty | 0 |
| Fuel exhausted while reading or checking | `incomplete` | `Error: fuel exhausted ...` | 2 |
| Invalid proof, input or runtime error | empty | `Error: ...` | 1 |

Diagnostics are flushed before the verdict, so `correct` or `incomplete` is
the final line even when stdout and stderr are combined. `incomplete` means
checking could not finish; increase `--fuel` and try again. A failed
refutation check is an error.

`correct` means this generated checker accepted a refutation of the file's
assumptions. It does not supply a soundness theorem or compare those
assumptions with a separate SMT-LIB input.

The parser reads declarations, definitions, `let`, indexed operators, literals,
non-parametric datatype declarations, `assume`, `assume-push`, `step` and
`step-pop`. Named premises are resolved against the current proof scope.
Printed step conclusions are redundant: the checker recomputes them from the
rule and premises. `include` and `reference` do not read other files; the
compiled CPC signature supplies the rules and operators. Unsupported syntax
is reported as an input error.

[`test/cpc/`](test/cpc/) contains small examples. The syntax table in
`Cpc/Runtime/syntax.json` records the CPC operator spellings and rules; it is
generated from the Eunoia signature and says so at the top. Each executable
build binds that table to the constructors in the committed Isabelle theory and
fails if a recorded constructor is missing.

## Receiving a generated calculus

The generator, templates, reader and installer are maintained here. Regenerate
from the committed CPC snapshot with:

```bash
scripts/install.sh
scripts/install.sh --check
python3 test/generator.py
```

The first run downloads the exact Ethos revision in `generator/inputs.json`
and builds `build/generator/iogos-eoc` against its generic compiler passes.
Dependencies and temporary output stay under the ignored `build/` directory.
`--check` regenerates and compares every installed artifact without writing to
`Cpc/` or `ROOTS`; CI runs this check without Isabelle. `--no-build` reuses an
already built generator. Normal runs reconfigure and rebuild incrementally.

An existing Ethos source tree, or an alternative signature, can be named
explicitly:

```bash
scripts/install.sh --ethos-dir /path/to/ethos
scripts/install.sh --signature /path/to/cvc5/proofs/eo/cpc/Cpc.eo --output-dir build/trial
```

`ETHOS_DIR` is also accepted as the default for `--ethos-dir`. This override
uses the named compiler sources in place of the pin. `--semantics` overrides
the local CPC configuration; `--build-dir` and `--jobs` control the generator
build. Run `scripts/install.sh --help` for all options. The former `EOC_*`
settings and the external `install_iogos` script are no longer used.

The CPC snapshot comes from the version committed by Logos, whose exact
revision, path and SHA-256 are recorded here. Updating it means replacing
`generator/defs/Cpc.eo`, updating that provenance, regenerating and reviewing
the diff. [Generation notes](docs/generation.md) record the migration comparison
and the four upstream native changes it found.

### What the run writes

The installer generates first and copies second, so a failed generation leaves
the previously installed calculus untouched. On success it writes:

- `Cpc/ROOT`, declaring `session Cpc = HOL +` with `Cpc_Spec` as its theory;
- `Cpc/Cpc_Checker.thy` and `Cpc/Cpc_Spec.thy`, each under an installation
  banner naming where it came from;
- `Cpc/Runtime/Parser.ML`, `Cpc/Runtime/Sexp.ML`, `Cpc/Runtime/syntax.json` and
  `Cpc/Runtime/generate_syntax.py` -- the reader and the table it is configured
  from;
- a `Cpc` line in `ROOTS`, added once, preserving the entries already there.

Running it again replaces the seven generated files listed above. Everything
else in `Cpc/Runtime/` is handwritten and is left alone, as is the whole of
`Cpc/Soundness/` -- see [Layout](#layout). **Nine files share
`Cpc/Runtime/`, four of them installer-owned.** Edit their source templates in
`plugins/isabelle_meta/` and regenerate; the
[artifact table](docs/generation.md#generated-files) maps each output to its
source. The theories and ML reader files carry an installation banner; `ROOT`,
`syntax.json` and `generate_syntax.py` do not carry that banner.

The generated theories contain no `sorry` and no termination axioms.

### Committing what arrives

The generated session is committed, exactly as Logos commits its generated
Lean: it is what makes this repository readable and buildable without running
the compiler. So a regeneration is a reviewable diff. Commit changed inputs,
pins, templates and generated output together, including `ROOTS` if its
registration changed. Say which input and compiler revisions were used; see
[updating the inputs](docs/generation.md#updating-the-inputs).

## Layout

| Path | Written by | Contents |
| --- | --- | --- |
| `Cpc/` | generated and by hand | the CPC checker, obligations and soundness development |
| `Cpc/ROOT`, `Cpc/*.thy` | `scripts/install.sh` | the generated checker session |
| `Cpc/Soundness/` | by hand | the soundness session over the generated checker |
| `Cpc/Runtime/` | partly the installer, partly by hand | the installed CPC reader and its syntax table, and the code export, command line and native build written here |
| `ROOTS` | partly the installer | the sessions this tree offers `isabelle build -D .` |
| `plugins/isabelle_meta/` | maintained here | the Isabelle code generator and its theory/reader templates |
| `generator/` | maintained here | compiler build, pinned inputs and CPC configuration |
| `scripts/` | by hand | generation, installation and build entry points |
| `docs/` | by hand | notes, indexed in [`docs/README.md`](docs/README.md) |
| `test/` | by hand | generator and executable regressions, migration comparison fixtures and CPC proof examples |

`Cpc/` contains one feature: the checker and the development of its soundness.
The generated theories stay at its top level and the generated reader in
`Cpc/Runtime/`, listed under [What the run writes](#what-the-run-writes);
handwritten theories belong in `Cpc/Soundness/`, which the installer
preserves. `Soundness` remains a separate
Isabelle session whose parent is `Cpc`, importing `Cpc.Cpc_Spec`. The runtime
export is another child session in `Cpc/Runtime/`. All three session directories
are registered in `ROOTS`.

## The generated interface

Generated names preserve underscores and turn hyphens, dots, and colons into
underscores. Programs drop the compiler's `$eo_prog_`, `$eo_`, or leading `$`
wrapper and take a `p_` prefix: `$eo_prog_arith-elim-int-gt` becomes
`p_arith_elim_int_gt`, with `obligation_arith_elim_int_gt` in the specification.
Common symbolic operators get word names, such as `Term_Op_eq` and
`Term_Op_implies`. Other punctuation uses readable markers (`at_`, `dollar_`)
or `_xhh` byte escapes. Numeric suffixes distinguish names that would otherwise
collide; rule programs receive their names before helpers.
Constructors carry their datatype's name (`CCmd_step`, `Term_Apply`). Large
enumerations are split into chunks; public rule names such as `CRule_contra`
are abbreviations over those constructors. Signature symbols get `Term_Op_`
abbreviations, which keeps a user operator named `Stuck` distinct from
`Term_Stuck`.

### Running the checker

```isabelle
check_refutation :: "nat => CArgList => CCmdList => bool"
```

`check_refutation fuel assumptions commands` runs the generated command
interpreter and returns `True` only when `p_checker_is_refutation` returns
`Some True`. `fuel` bounds the *depth of program calls* rather than total work.
Generated programs return an option, so exhausting the budget propagates
`None`, which cannot be mistaken for acceptance. EO evaluation failure is a
separate outcome, `Some Term_Stuck` in term-valued programs. Relating acceptance
to unsatisfiability requires the soundness development described below.

A proof is a `CCmdList` of `CCmd_assume_push`, `CCmd_check_proven`, `CCmd_step`
and `CCmd_step_pop` (under their encoded names), and closed goals are decided
by `eval`:

```isabelle
lemma "check_refutation 100 assumptions contradiction"
  by eval
```

### The obligations

`Cpc_Spec` defines, for each rule, an `obligation_<rule>` predicate: that
whenever the rule's program returns a result and that result is not
`Term_Stuck`, the result is `valid`. `valid` is a parameter -- the
interpretation of terms, and the premises each obligation holds under, belong
to the importing theory. It also defines

```isabelle
checker_sound_for unsatisfiable =
  (ALL fuel assumptions commands.
    check_refutation fuel assumptions commands --> unsatisfiable assumptions)
```

and `checked_refutation`, which applies it. These are where a soundness
development starts. They assert nothing on their own.

## Related

- [Logos](https://github.com/cvc5/logos) -- the Lean checker, further along
- [Ethos](https://github.com/cvc5/ethos) -- Eunoia and the generic compiler passes
- [cvc5](https://github.com/cvc5/cvc5) -- the solver whose proofs CPC describes

## About the name

**iogos** is *Isabelle* wearing [Logos](https://github.com/cvc5/logos)'s name:
the `L` of the Lean checker swapped for the `i` of the prover this one is
written in. Logos is λόγος — reason, and the account you can give of it — which
is what a proof checker is for, and this repository is the same account given
in a different logic. The joke is that the two names differ by one letter
because the two checkers target different provers while sharing a calculus,
signature and Eunoia compiler front end.

It is a poor name to search for and an easy one to mistype, which is the
argument against it. The argument for it is that anybody who knows what Logos
is can guess what this is, and that is most of what a name has to do here.

## How this repository is maintained

**Human maintainers:** [the current list in `policy.md`](https://github.com/ajreynol/kanon/blob/main/docs/policy.md#human-maintainers).

**Written by AI agents, under light human supervision.** An agent working in
this checkout writes what is here; a person directs it, reads what is
published, and decides what is carried anywhere else. **Nothing leaves this
repository by machine.**

**What the supervision does not cover.** Nobody vets the internal design, and
no line of the generated checker in `Cpc/` has been read by a person — it is
2.2 MB of machine-written Isabelle, committed because that is what makes this
tree buildable, not because it has been reviewed. The claims this page makes
about Ethos, Logos and cvc5 are read from those trees and are the reading of
whoever did it, correctable by the repository they are about. The checks
described above report the properties they exercise and nothing else; in
particular, **nothing here establishes that any proof this checker accepts is
correct.**

How this repository is run, the footing it records, and the policy check it
measures itself against are in
[`docs/maintenance.md`](docs/maintenance.md). The documents under it are
indexed in [`docs/README.md`](docs/README.md).
