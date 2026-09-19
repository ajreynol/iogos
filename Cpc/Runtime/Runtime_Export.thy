theory Runtime_Export
  imports "Cpc.Cpc_Checker" "HOL-Library.Code_Target_Numeral"
begin

text \<open>Conversions for the unverified command-line reader.\<close>

definition runtime_nat :: "integer \<Rightarrow> nat" where
  "runtime_nat n = nat_of_integer n"

definition runtime_int :: "integer \<Rightarrow> int" where
  "runtime_int n = int_of_integer n"

definition runtime_rational :: "integer \<Rightarrow> integer \<Rightarrow> Term" where
  "runtime_rational n d = Term_Rational
    (of_int (int_of_integer n) / of_int (int_of_integer d))"

ML_file "Compact_Cases.ML"
ML_file "../../test/compact_cases.ML"

export_code open check_refutation p_checker_is_refutation p_typeof p_nil
  runtime_nat runtime_int runtime_rational
  in SML_CPC module_name CPC file_prefix cpc

end
