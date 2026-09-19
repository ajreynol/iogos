(* Keep generated failure patterns compact. Isabelle flattens nested pattern
   matches into disjoint constructor clauses; spelling out every failure path
   makes some CPC rules several megabytes of ML. This serializer adaptation
   replaces a group of constant NONE results by a final wildcard only when
   none of the removed patterns can overlap a retained pattern. Cases whose
   primitive expression contains an undefined constant are left untouched. *)
structure Cpc_Compact_Cases = struct
open Code_Thingol;

fun disjoint is_constructor (p, q) =
  case (unfold_app p, unfold_app q) of
    ((IConst a, ps), (IConst b, qs)) =>
      if is_constructor (#sym a) andalso is_constructor (#sym b) then
        #sym a <> #sym b orelse
          (length ps = length qs andalso exists (disjoint is_constructor) (ps ~~ qs))
      else false
  | _ => false;

fun has_undefined is_undefined (IConst {sym = Code_Symbol.Constant name, ...}) = is_undefined name
  | has_undefined _ (IConst _) = false
  | has_undefined _ (IVar _) = false
  | has_undefined is_undefined (f `$ x) =
      has_undefined is_undefined f orelse has_undefined is_undefined x
  | has_undefined is_undefined (_ `|=> (body, _)) = has_undefined is_undefined body
  | has_undefined is_undefined (ICase {primitive, ...}) = has_undefined is_undefined primitive;

fun none_clause (_, IConst {sym = Code_Symbol.Constant name, ...}) =
      name = \<^const_name>\<open>None\<close>
  | none_clause _ = false;

fun compact is_constructor is_undefined primitive clauses =
  let
    val (failures, retained) = List.partition none_clause clauses;
    val safe = length failures > 1 andalso length retained <= 32
      andalso not (has_undefined is_undefined primitive)
      andalso forall (fn (p, _) => forall (fn (q, _) => disjoint is_constructor (p, q)) retained) failures;
  in
    if safe then retained @ [(IVar NONE, snd (hd failures))]
    else clauses
  end;

fun rewrite is_constructor is_undefined is_native record =
  let
    fun walk (t as IConst _) = t
      | walk (t as IVar _) = t
      | walk (f `$ x) = walk f `$ walk x
      | walk (v `|=> (body, ty)) = v `|=> (walk body, ty)
      | walk (ICase {term, typ, clauses, primitive}) =
          if is_native primitive then
            ICase {term = term, typ = typ, clauses = clauses, primitive = walk primitive}
          else let
            val clauses' = compact is_constructor is_undefined primitive clauses;
            val _ = record (length clauses - length clauses');
          in ICase {term = walk term, typ = typ,
            clauses = map (apsnd walk) clauses', primitive = primitive} end;
  in walk end;

fun program thy input =
  let
    (* Target-native constructors such as Pair are absent from the reduced
       program graph, but still have constructor metadata in the theory. *)
    fun is_constructor (Code_Symbol.Constant name) = Code.is_constr thy name
      | is_constructor _ = false;
    val is_undefined = Code.is_undefined thy;
    val removed = Unsynchronized.ref 0;
    (* The SML serializer prints the primitive expression for target-native
       cases (e.g. HOL.If). Their constants have been removed from this graph
       by target projection. Traverse that representation instead of the
       unused clauses, without expanding both copies of every nested case. *)
    fun is_native primitive = case unfold_const_app primitive of
        SOME ({sym = sym as Code_Symbol.Constant _, ...}, _) =>
          not (Code_Symbol.Graph.defined input sym)
      | _ => false;
    val walk = rewrite is_constructor is_undefined is_native
      (fn n => removed := !removed + n);
    val output = Code_Symbol.Graph.map (K (Code_Thingol.map_terms_stmt walk)) input;
    val _ = writeln ("CPC export: compacted " ^ string_of_int (!removed) ^ " failure clauses");
  in output end;
end;

val _ = Theory.setup (fn thy => Code_Target.add_derived_target
  ("SML_CPC", [("SML", Cpc_Compact_Cases.program thy)]) thy);
