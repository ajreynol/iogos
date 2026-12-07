# Maintaining iogos

The entry point for a maintainer of this repository, at the path the Eunoia
ecosystem's shared repository policy says anybody can guess.

**Footing:** `associate` — held to the Eunoia ecosystem's shared
repository policy by this repository's own choice, and owing that ecosystem
nothing. The obligation is self-imposed: it is recorded here, this repository
answers to it by itself, and nobody is owed it. It is kept off the front page
because there is not yet enough here to put behind a declaration — this tree is
not published, it is one person's working tree, and the committed generated
checker has no soundness proof, so announcing membership on the README would
oversell what is in it. The claim moves here rather than being dropped, so that
a reader has a line to hold this repository to.

## What this repository is responsible for

The Isabelle backend and its installed calculus are maintained here. Ethos
supplies the generic compiler front end at the revision we pin. Ours:

- **The Isabelle generator.** `plugins/isabelle_meta/`, its build under
  `generator/`, the pinned CPC snapshot and configuration in `generator/defs/`,
  and `scripts/generate.py` / `scripts/install.sh`. See
  [generation and migration checks](generation.md).

- **The command-line checker's front end.** `Cpc/Runtime/Main.ML`, the code
  export in `Cpc/Runtime/Runtime_Export.thy`, the serializer adaptation in
  `Cpc/Runtime/Compact_Cases.ML`, and the native build in
  `Cpc/Runtime/build_native.py`. The reader beside them is installed; see
  [Layout](../README.md#layout).
- **The executable's regression tests.** `test/checker.py` exercises
  acceptance, rejection, input errors and fuel exhaustion against the built
  executable, and `test/build_native.py` exercises the native build itself.
  `test/generator.py` checks generation, installation and the archived-output
  comparison without Isabelle.
  They test examples, not the checker's soundness.
- **The soundness development.** `Cpc/Soundness/`, once there is an
  interpretation for its obligations to be stated against.
- **Build resources.** Timeouts, job and thread counts, and whether CI can host
  the build at all are ours to measure and set.

Changes to Isabelle generation belong here. Changes to generic Eunoia compiler
passes belong upstream in Ethos. Historical correspondence is retained in
[`discussion.md`](discussion.md).

## The policy check

[`.github/workflows/anoieu.yml`](../.github/workflows/anoieu.yml) runs the
shared policy checker on every push and pull request, as `anoieu / policy`.
What it reads is this tree; what it is read against is the marker above.

| | |
| --- | --- |
| checker | [anoieu](https://github.com/ajreynol/anoieu), `scripts/policy_check.py` |
| pinned revision | `662c79f90962bb4aab49ada5e44ce650caec2993` |
| policy text | [`docs/policy.md`](https://github.com/ajreynol/kanon/blob/main/docs/policy.md) in [kanon](https://github.com/ajreynol/kanon), read at commit `8aa8311ae5` |

**This repository pins a checker commit rather than naming a policy contract.**
Both forms satisfy the policy; what differs is what may move underneath a green
build. A pin moves when somebody here moves it, which is what a reader of a red
build on this tree can assume.

The pin is a commit and never a branch, because a run that can turn green
without anybody committing is not evidence that a commit was good. Move it only
to a commit where anoieu's own CI is green, and ask the checker about that
commit rather than about its tip.

**What the check prints here is a measurement.** An associate owes this
ecosystem nothing, so a failing run is nobody's fault, obliges this repository
to nothing, and counts toward nothing. It is run because reading the result
back against the line above is worth having, not because anybody is due it.
