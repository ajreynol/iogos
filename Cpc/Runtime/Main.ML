structure Iogos = struct
fun usage () =
  print ("Usage: iogos [--fuel N] PROOF.cpc\n\n" ^
    "Check a CPC proof using code exported from Isabelle/HOL.\n" ^
    "Exit status: 0 accepted, 1 rejected, 2 input/runtime error or exhausted fuel.\n" ^
    "The default fuel is 10000. Use - to read standard input.\n");

fun error message =
  (TextIO.output (TextIO.stdErr, "iogos: " ^ message ^ "\n");
   TextIO.flushOut TextIO.stdErr; Posix.Process.exit 0w2);

fun readFile "-" = TextIO.inputAll TextIO.stdIn
  | readFile path =
      let val stream = TextIO.openIn path
      in (TextIO.inputAll stream before TextIO.closeIn stream)
        handle exn => (TextIO.closeIn stream; raise exn) end;

fun run args =
  let
    fun options ["--help"] _ = (usage (); OS.Process.exit OS.Process.success)
      | options ["-h"] _ = (usage (); OS.Process.exit OS.Process.success)
      | options ("--fuel" :: n :: rest) _ =
          (case CpcParser.integer n of
             SOME fuel => if fuel >= 0 then options rest fuel else error "fuel must be nonnegative"
           | NONE => error "fuel must be a nonnegative integer")
      | options [path] fuel =
          if String.isPrefix "-" path andalso path <> "-" then error ("unknown option " ^ path)
          else (path, fuel)
      | options _ _ = (usage (); error "expected one proof file");
    val (path, fuel) = options args 10000;
    val budget = CPC.runtime_nat fuel;
    val (assumptions, commands) = CpcParser.parse budget (readFile path);
  in
    case CPC.p_checker_is_refutation budget assumptions commands of
      SOME true => (print "accepted\n"; OS.Process.exit OS.Process.success)
    | SOME false => (print "rejected\n"; OS.Process.exit OS.Process.failure)
    | NONE => error "fuel exhausted; increase --fuel"
  end;

fun main () = run (CommandLine.arguments ())
  handle CpcSexp.Error message => error message
       | CpcParser.Fuel => error "fuel exhausted while reading terms; increase --fuel"
       | IO.Io {name, function, cause} => error (function ^ " " ^ name ^ ": " ^ General.exnMessage cause)
       | exn => error (General.exnMessage exn);
end;

fun main () = Iogos.main ();
