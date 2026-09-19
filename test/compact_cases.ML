(* Exhaustive finite-model regression checks for the export adaptation. These
   exercise both the rewrite and cases in which it must decline to rewrite. *)
local
  open Code_Thingol;
  val ty = ITyVar "a";
  fun node name args = IConst {sym = Code_Symbol.Constant name, typargs = [],
    dictss = [], dom = replicate (length args) ty, range = ty, annotation = NONE} `$$ args;
  val yes = node "Test.True" [];
  val no = node "Test.False" [];
  val absent = node \<^const_name>\<open>None\<close> [];
  fun present x = node "Test.Some" [x];
  fun pair x y = node "Test.Pair" [x, y];
  val wildcard = IVar NONE;
  val undef_name = \<^const_name>\<open>undefined\<close>;
  fun constructor (Code_Symbol.Constant name) = name <> "Test.function"
    | constructor _ = false;
  val is_undefined = fn name => name = undef_name;

  fun match (IVar NONE) _ env = SOME env
    | match (IVar (SOME name)) value env = SOME ((name, value) :: env)
    | match pattern value env =
        (case (unfold_app pattern, unfold_app value) of
          ((IConst p, ps), (IConst q, qs)) =>
            if #sym p = #sym q andalso length ps = length qs then
              fold (fn (a, b) => fn state => Option.mapPartial (match a b) state) (ps ~~ qs) (SOME env)
            else NONE
        | _ => NONE);
  fun substitute env (IVar (SOME name)) = the (AList.lookup (op =) env name)
    | substitute env (a `$ b) = substitute env a `$ substitute env b
    | substitute _ value = value;
  fun evaluate [] _ = NONE
    | evaluate ((pattern, rhs) :: clauses) value =
        (case match pattern value [] of NONE => evaluate clauses value
        | SOME env => SOME (substitute env rhs));
  fun require condition message = if condition then () else error ("CPC export test: " ^ message);
  val values = maps (fn a => map (pair a) [yes, no]) [yes, no];
  val failures_first = [(pair no wildcard, absent), (pair yes no, absent),
    (pair yes yes, present yes)];
  val variable_result = [(pair no yes, absent), (pair no no, absent),
    (pair yes (IVar (SOME "x")), present (IVar (SOME "x")))];
  fun test primitive clauses values should_change =
    let val compacted = Cpc_Compact_Cases.compact constructor is_undefined primitive clauses
    in
      require ((compacted <> clauses) = should_change) "unexpected rewrite decision";
      List.app (fn value => require (evaluate clauses value = evaluate compacted value)
        "rewritten match changed its result") values
    end;
  val _ = test yes failures_first values true;
  val _ = test yes variable_result values true;
  val _ = test yes (rev failures_first) values true;
  val _ = test yes [(yes, absent), (no, absent)] [yes, no] true;
  val _ = test yes [(pair yes yes, present yes), (wildcard, absent)] values false;
  val _ = test yes [(wildcard, absent), (pair yes yes, present yes), (pair no no, absent)] values false;
  val _ = test (node undef_name []) failures_first values false;
  val _ = test (node "Test.function" [node undef_name []]) failures_first values false;
  val inner = ICase {term = pair yes yes, typ = ty,
    clauses = failures_first, primitive = yes};
  val outer = ICase {term = yes, typ = ty,
    clauses = [(yes, inner), (no, absent)], primitive = node "Test.native" [inner]};
  fun native t = case unfold_const_app t of
      SOME ({sym = Code_Symbol.Constant "Test.native", ...}, _) => true
    | _ => false;
  val rewritten = Cpc_Compact_Cases.rewrite constructor is_undefined native (K ()) outer;
  val _ = (case rewritten of
      ICase {primitive = _ `$ ICase {clauses, ...}, ...} =>
        require (length clauses = 2) "missed a case inside native syntax"
    | _ => error "CPC export test: unexpected native expression");
  val _ = writeln "CPC export optimizer: finite-model regression checks passed";
in end;
