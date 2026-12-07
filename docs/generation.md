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

Run from a checkout with Python 3.9+, CMake, a C++17 compiler and GMP headers:

```bash
scripts/install.sh
scripts/install.sh --check
python3 test/generator.py
```

The first command fetches the pinned public Ethos archive, builds the compiler
and installs seven generated files. Subsequent builds are incremental. The
second command regenerates into a temporary directory and compares all seven
files and the `Cpc` registration in `ROOTS`. It exits 1 on drift, without
changing installed files. All three commands work without Isabelle.

`--ethos-dir PATH` (or `ETHOS_DIR`) supplies an alternative upstream source
tree. No generation output is written into that tree. `--signature`,
`--semantics` and `--output-dir` support experiments; `--calc-name` and
`--rules` support smaller sessions and require `--output-dir`. `--no-build`
uses an existing generator, including its last configured templates.

On a compiler or input update, change the pin or snapshot and its provenance,
regenerate, and inspect the theories and reader table together. The archived
comparison fixture deliberately fails when output changes beyond the recorded
migration; update it only after reviewing and documenting those differences.

## Migration comparison, 2026-12-07

All nine files in `plugins/isabelle_meta/` were copied from the archived
revision above. The only source adjustment was the include path for
`meta_reduce_plugin.h`; theory generation and reader behavior were preserved.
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
