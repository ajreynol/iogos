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
[Logos](https://github.com/ajreynol/logos), the verified SMT proof checker
written in Lean. It holds an executable proof checker for the Cooperating Proof
Calculus (CPC), together with the soundness scaffolding that a proof
development about that checker starts from.

The checker is not written by hand. It is compiled from the definition of CPC
written in *Eunoia*, the logical framework of the proof checker
[Ethos](https://github.com/cvc5/ethos), in which proof calculi are defined as
*signatures*. CPC is the signature cvc5 emits its proofs in, maintained at
https://github.com/cvc5/cvc5/blob/main/proofs/eo/cpc/Cpc.eo. The compilation is
performed by the Eunoia compiler `ethos-eoc` and its `isabelle-meta` backend,
documented at https://github.com/cvc5/ethos/blob/main/tools/eoc/README.md.

**This repository is currently scaffolding.** The generated checker and
obligations are committed in `Cpc/`; the handwritten soundness development in
`Cpc/Soundness/` is still a placeholder.

## Status

The Isabelle backend is at its initial stage, and this repository inherits its
boundaries. What arrives is:

- an executable checker for the whole CPC signature, `Cpc_Checker.thy`;
- one proof obligation per rule plus a soundness predicate, `Cpc_Spec.thy`.

What is *not* here, and is future work:

- **no soundness proof.** `Cpc_Spec` states obligations against a supplied
  interpretation; it does not discharge them and does not assert that the
  checker is sound.
- **no SMT-LIB model semantics.** Logos has one (`Cpc/SmtModel.lean`); the
  Isabelle backend does not consume the `model-smt` stage yet, so there is
  nothing here yet for the obligations to be stated against.
- **no cut-down `CpcMini`-style session** for developing proofs against.

The command-line reader and runner live in `Cpc/Runtime/`. They accept CPC
s-expression proofs and execute Standard ML exported from `Cpc_Checker.thy`.
The reader is handwritten and unverified. `test/checker.py` exercises the
executable's acceptance, rejection, input errors and fuel exhaustion.

## Requirements

- **Isabelle**, to build what is installed. Tested with **Isabelle2025-2**.
  Nothing here needs Isabelle in order to *generate* or *install* a calculus --
  only to build one.
- An **Ethos checkout** with `ethos-eoc` built, to regenerate the calculus. See
  [Receiving a generated calculus](#receiving-a-generated-calculus).
- **Python 3, `g++`, and the GMP development library**, to build the executable.
  Poly/ML is included in the Isabelle distribution. Ethos and Lean are not
  needed to build the committed checker.

The scripts find Isabelle through `$ISABELLE`, then `isabelle` on `PATH`, then
`~/isabelle/bin/isabelle`.

For a fresh Linux installation (Ubuntu/Debian):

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

The first full `Cpc` build on the development machine took about 14 minutes
with one build job and two ML threads. `/usr/bin/time` reported a maximum
resident set size of approximately 7.4 GiB. Later builds reuse the session
image. `scripts/build-checker.sh` uses those job and thread limits by default;
extra arguments are passed to `isabelle build`.

The runtime export took another five minutes. Compacting the failure patterns
reduced the exported ML from 106 MiB to 4 MiB; the resulting executable is
about 6 MiB. A rebuild with both caches populated took four seconds. The
executable passes all 30 local regression tests and all 14 s-expression CPC
examples in the referenced Logos checkout.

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
`Cpc/Runtime/syntax.json` records the CPC operator spellings and rules; its
provenance is included in the file. Each executable build binds that table to
the constructors in the committed Isabelle theory and fails if a recorded
constructor is missing.

## Receiving a generated calculus

The calculus is installed by `tools/eoc/cpc/install_iogos` in the Ethos
checkout, which compiles the entire CPC signature and copies the session it
publishes into this tree. Run it through the wrapper:

```bash
scripts/install.sh
```

This wrapper requires an Ethos revision containing `tools/eoc/cpc/install_iogos`
(for example, `bdc22f81` on the `ethosEoc3` development branch). The installer
and Isabelle backend are not present in every Ethos branch. Building the
committed theories does not need the installer.

The wrapper points the installer at this repository and otherwise stays out of
the way; every `EOC_*` setting the installer documents still applies. The ones
that matter most here:

| Variable | Meaning |
| --- | --- |
| `ETHOS_DIR` | the Ethos checkout (default `~/ethos`) |
| `BUILD_DIR` | where `ethos-eoc` is built (default `$ETHOS_DIR/build-eoc`) |
| `EOC_NO_BUILD=1` | do not rebuild `ethos-eoc` first |
| `EOC_CPC_INPUT` | the CPC signature to compile (default: a sibling `cvc5-ajr` checkout, else `~/cvc5/proofs/eo/cpc/Cpc.eo`) |
| `EOC_SEMANTICS` | the signature saying what CPC's symbols mean to the model |

For example, against an already-built compiler:

```bash
EOC_NO_BUILD=1 scripts/install.sh
```

### What the run writes

The installer generates first and copies second, so a failed generation leaves
the previously installed calculus untouched. On success it writes:

- `Cpc/ROOT`, declaring `session Cpc = HOL +` with `Cpc_Spec` as its theory;
- `Cpc/Cpc_Checker.thy` and `Cpc/Cpc_Spec.thy`, each under an installation
  banner naming where it came from;
- a `Cpc` line in `ROOTS`, added once, preserving the entries already there.

Running it again replaces `Cpc/ROOT` and the top-level `.thy` files it emits.
It preserves subdirectories, including the handwritten `Cpc/Soundness/`
session -- see [Layout](#layout).

The generated theories contain no `sorry` and no termination axioms.

### Committing what arrives

The generated session is committed, exactly as Logos commits its generated
Lean: it is what makes this repository readable and buildable without running
the compiler. So a regeneration is a reviewable diff. Commit `Cpc/` and the
`ROOTS` line together, and say in the message which CPC revision was compiled.

## Layout

| Path | Written by | Contents |
| --- | --- | --- |
| `Cpc/` | generated and by hand | the CPC checker, obligations and soundness development |
| `Cpc/ROOT`, `Cpc/*.thy` | `scripts/install.sh` | the generated checker session |
| `Cpc/Soundness/` | by hand | the soundness session over the generated checker |
| `Cpc/Runtime/` | by hand and recorded syntax data | code export, CPC parser and executable runner |
| `ROOTS` | partly the installer | the sessions this tree offers `isabelle build -D .` |
| `scripts/` | by hand | the install and build wrappers |
| `docs/` | by hand | notes, indexed in [`docs/README.md`](docs/README.md) |
| `test/` | by hand | executable regression tests and CPC proof examples |

What we would like the compiler to generate differently, and why, is collected
in [`docs/discussions.md`](docs/discussions.md). The largest item is that the
Isabelle backend emits one 2.1 MB theory where the Lean backend emits one
module per rule.

`Cpc/` contains one feature: the checker and the development of its soundness.
Generated files stay at its top level; handwritten theories belong in
`Cpc/Soundness/`, which the installer preserves. `Soundness` remains a separate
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
Constructors carry their datatype's name (`CRule_contra`, `Term_Apply`), and
signature symbols get `Term_Op_` abbreviations, which is what keeps a user
operator named `Stuck` distinct from `Term_Stuck`.

### Running the checker

```isabelle
check_refutation :: "nat => CArgList => CCmdList => bool"
```

`check_refutation fuel assumptions commands` accepts exactly when the commands
refute the assumptions. `fuel` bounds the *depth of program calls* rather than
total work, and every generated program returns an option, so exhausting the
budget propagates `None` -- it can never be mistaken for acceptance. The public
checker accepts only `Some True`. EO evaluation failure is a separate outcome,
`Some Term_Stuck`.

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

- [Logos](https://github.com/ajreynol/logos) -- the Lean checker, further along
- [Ethos](https://github.com/cvc5/ethos) -- Eunoia, `ethos-eoc`, and the
  `isabelle-meta` backend
- [cvc5](https://github.com/cvc5/cvc5) -- the solver whose proofs CPC describes

## Maintaining iogos

How this repository is run, the footing it records, and the policy check it
measures itself against are in
[`docs/maintenance.md`](docs/maintenance.md). The documents under it are
indexed in [`docs/README.md`](docs/README.md).
