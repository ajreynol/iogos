theory Soundness
  imports "Cpc.Cpc_Spec"
begin

text \<open>
  The soundness development over the generated CPC checker. This session is
  written by hand in \<^verbatim>\<open>Cpc/Soundness/\<close>, alongside the generated
  checker but in a separate session whose parent is \<^verbatim>\<open>Cpc\<close>.
  The installer replaces the generated session's ROOT and top-level theory
  files; it preserves this handwritten subdirectory.

  Nothing is proven here yet. What \<^verbatim>\<open>Cpc_Spec\<close> supplies is the
  starting point rather than the result: an obligation per rule, stated against
  a \<^verbatim>\<open>valid\<close> predicate it leaves as a parameter, and
  \<^verbatim>\<open>checker_sound_for\<close>, a separate predicate for whole-checker
  soundness. Discharging the rule obligations alone does not establish that
  predicate. Neither asserts that the checker is sound.

  Two things are needed before an obligation can be stated, let alone proven,
  and the first is not a proof at all:

    \<^item> an interpretation of the term datatype --- a definition in HOL of
      what an SMT-LIB term means, independent of the checker, which is what
      supplies \<^verbatim>\<open>valid\<close> and what \<^verbatim>\<open>unsatisfiable\<close> in
      \<^verbatim>\<open>checker_sound_for\<close> ranges over. The Lean checker Logos has
      model semantics generated through the \<^verbatim>\<open>model-smt\<close> stage.
      The Isabelle backend retains an experimental model emitter, but this
      repository's installer publishes only the checker and its obligations.
      No interpretation is installed here yet.

    \<^item> the premises each rule holds under. An obligation as generated is
      unconditional in its arguments; a rule that is sound only for
      well-sorted, well-scoped arguments needs those stated, and where they are
      stated is here.

  Until the first of those lands, this theory is a placeholder that keeps the
  session buildable and marks where the development goes.
\<close>

end
