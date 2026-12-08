# Generating the Isabelle session

This repository owns `plugins/isabelle_meta/`, including the C++ emitter,
Isabelle templates and reader templates. `generator/CMakeLists.txt` links it
with Ethos's core, desugar and trim passes into `build/generator/iogos-eoc`.
No patch to an Ethos checkout or development branch is required.

`generator/inputs.json` records these inputs:

| Input | Revision | Purpose |
| --- | --- | --- |
| Ethos | `649c364ff1e4ec89c43dcfeacad1f2566581b5e6` | Mainline compiler sources, matching the compiler pin in the local Logos checkout at migration |
| Logos | `9bf9578590ef49e5755c85075ce9b362b170345a` | Source of `install/defs/Cpc.cached.eo`, copied to `generator/defs/Cpc.eo` with its SHA-256 recorded |
| Archived Isabelle backend | `dc1678daa6ac1d1efc6571529860e780dbced922` | Origin of the port, recorded for provenance only |

iogos previously had no CPC pin. The recorded CPC snapshot was taken from the
version committed by Logos rather than from the moving sibling cvc5 checkout.
It contains 618 rules; 616 are compiled. `trust` remains excluded by its
`:sorry` declaration, and the local configuration continues to exclude
`beta-reduce`, `lambda` and the latter's helper programs.

`generator/defs/Cpc.eos` retains the nil predicates and exclusions of the old
`development-cpc.eos`. Removing its unused model and Lean configuration was
checked to leave all seven generated artifacts byte-identical. The experimental
model emitter and its template are retained in the backend, but no model pass
is exposed by this installer.

Run from a checkout with Python 3.9+, CMake 3.12+, a C++17 compiler and GMP
headers. The first run also needs network access to fetch the pinned Ethos
archive; later runs reuse it under `build/deps/`:

```bash
scripts/install.sh
scripts/install.sh --check
python3 test/generator.py
```

The first command fetches the pinned public Ethos archive, builds the compiler
and installs seven generated files. Subsequent builds are incremental. The
second command regenerates into a temporary directory and compares all seven
files and the `Cpc` registration in `ROOTS`. It exits 1 on drift, without
changing installed files. The test command uses the already built generator.
All three commands work without Isabelle.

## Installer options

`scripts/install.sh --help` lists the supported command-line options. Relative
paths supplied on the command line are resolved from the current directory;
the defaults below are relative to the repository root.

| Option | Default and behavior |
| --- | --- |
| `--check` | Compare generated output with the destination and report drift; write no installed files |
| `--ethos-dir PATH` | Use `ETHOS_DIR` if set; otherwise fetch the pinned Ethos source. A named tree overrides the pin |
| `--build-dir PATH` | `build/generator`, containing `iogos-eoc` and the configured resource copies |
| `--jobs N` | The smaller of eight and the available CPU count; controls C++ build parallelism |
| `--no-build` | Reuse the compiled generator and its last configured templates; use the corresponding Ethos source tree |
| `--signature PATH` | `generator/defs/Cpc.eo`, whose SHA-256 is checked against `generator/inputs.json` |
| `--semantics PATH` | `generator/defs/Cpc.eos`, supplying nil predicates and exclusions |
| `--output-dir PATH` | Install into `Cpc/` if omitted; when supplied, write a standalone session there without registering it in `ROOTS` |
| `--calc-name NAME` | `Cpc`; another name requires `--output-dir` |
| `--rules NAME ...` | All eligible rules if omitted; selecting rules requires `--output-dir` |

For example, generate a smaller session from the pinned CPC input:

```bash
scripts/install.sh --rules contra --calc-name CpcContra --output-dir build/contra
```

An alternative signature still uses the CPC configuration and calculus name
unless those options are also supplied. Generation output is written into the
build directory and the selected destination, never into a supplied Ethos tree.
The old `BUILD_DIR`, `IOGOS_DIR` and `EOC_*` installer variables are not read.

## Generated files

The installer reads all generated artifacts before replacing installed files.
A generation failure preserves the previous installation. Handwritten runtime
files and the whole `Cpc/Soundness/` directory are preserved.

| Installed file | Source (templates are under `plugins/isabelle_meta/`) |
| --- | --- |
| `Cpc/Cpc_Checker.thy` | `isabelle_meta_reduce.cpp` and `isabelle_meta.thy` |
| `Cpc/Cpc_Spec.thy` | `isabelle_meta_reduce.cpp` and `isabelle_meta_spec.thy` |
| `Cpc/Runtime/Parser.ML` | `isabelle_meta_parser.ML`, with generated helper names substituted |
| `Cpc/Runtime/Sexp.ML` | `isabelle_meta_sexp.ML` |
| `Cpc/Runtime/syntax.json` | `isabelle_meta_reduce.cpp` and `isabelle_meta_syntax.json` |
| `Cpc/Runtime/generate_syntax.py` | `generate_syntax.py` |
| `Cpc/ROOT` | Written by `scripts/generate.py` |

The normal install also adds `Cpc` to `ROOTS` if absent, retaining existing
registrations. Neither a standalone `--output-dir` run nor `--check` modifies
that file. All templates are copied into the generator build during CMake
configuration; omit `--no-build` after editing a template.

## Updating the inputs

For a compiler update, change `ethos.revision` in `generator/inputs.json` and
run the installer without `--ethos-dir` or `ETHOS_DIR` overrides so it uses the
new pin. For a CPC update, replace `generator/defs/Cpc.eo` and update its source
repository, revision, original path and SHA-256 in the same JSON file. Keep
`generator/defs/Cpc.eos` in step with any intended configuration changes.

Regenerate and run `scripts/install.sh --check` and `python3 test/generator.py`.
Inspect the theories and reader table together and update the measured counts
in the README and these notes when they change. The archived comparison fixture
deliberately fails when output changes beyond the recorded migration; revise
it only after reviewing and documenting the new differences. Commit input and
pin changes together with the generated files and any reviewed fixture updates.

The pins are exact commits, not branch names. Normal regeneration uses only
the inputs recorded here; it does not inspect sibling checkouts or follow
upstream branch tips.

## Migration comparison, 2026-12-07

The nine backend source and template files in `plugins/isabelle_meta/` were
copied from the archived revision above. The only source adjustment was the
include path for `meta_reduce_plugin.h`; theory generation and reader behavior
were preserved.
Ethos's notices and author list are retained beside the port. The flattened CPC
input's source and notices are recorded under `generator/defs/`.

Two comparisons separated the infrastructure change from the newer CPC input:

1. Built the archived Ethos revision and ran its original Python
   `Pipeline.run_isabelle` on the pinned CPC snapshot. Ran the new installer
   with that same compiler revision. All seven generated artifacts matched
   byte for byte after removing the installation banner.
2. Built and ran the new installer against the pinned mainline Ethos revision
   on the same snapshot. Six companion artifacts, including `Cpc_Spec.thy`,
   matched byte for byte. After alpha-renaming only generated `tmpN` and `patN`
   locals per declaration, 1,079 of 1,083 `primrec` declarations and all other
   checker text matched. Four helpers changed with upstream native fixes:

| Helper | Change from the archived compiler |
| --- | --- |
| `p_to_bin` | Requires a nonnegative width strictly below 2^32 |
| `p_extract` | Clamps the high bit-vector extraction index to the input width |
| `p_list_repeat` | Requires the repeat count to be in [0, 2^32) |
| `p_pow` | Requires the exponent to be in [0, 2^32) |

These changes come from upstream's native definitions, including Ethos commit
`b8d65127` ("Fix discrepancies between emitted EO compilation and ethos
binary"), rather than changes to the Isabelle emitter. Local-variable
renaming preserves variable identity and repetition; constants, equations,
public names, constructor numbers and declaration order are compared exactly.
`test/generator/legacy.json` records the archived comparison hashes and the old
and new hashes of those four complete definitions. `test/generator.py` checks
the current output against that record, and CI also regenerates it from source.

Against the previously committed CPC theories, the snapshot adds 25 compiled
rules and removes none: the rule count grows from 591 to 616. All 223 operator
spellings and both parser definitions remain present. Rule enumeration indices
and generated temporary numbers shift as a consequence of the additions. The
public checker signature and its fuel/option interface are unchanged.

The generation regressions also exercise selected-rule compilation, metadata,
name collisions, unsupported native rejection, repeated installation,
`--check` detecting drift without writing, and preservation of handwritten
files and previous output after failure. No Isabelle distribution was installed
or invoked for this migration, and these checks do not establish HOL acceptance
or checker soundness.
