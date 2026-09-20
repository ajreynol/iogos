structure Iogos = struct
fun usage stream =
  TextIO.output (stream, "Usage: iogos [--fuel N] PROOF.cpc\n\n" ^
    "Check a CPC proof using code exported from Isabelle/HOL.\n" ^
    "Exit status: 0 correct, 1 error, 2 incomplete (exhausted fuel).\n" ^
    "The default fuel is 10000. Use - to read standard input.\n");

fun diagnostic message =
  (TextIO.output (TextIO.stdErr, "Error: " ^ message ^ "\n");
   TextIO.flushOut TextIO.stdErr);

fun report word status =
  (print (word ^ "\n"); TextIO.flushOut TextIO.stdOut; Posix.Process.exit status);

fun error message = (diagnostic message; Posix.Process.exit 0w1);

fun incomplete message = (diagnostic message; report "incomplete" 0w2);

(* Opening a directory succeeds on POSIX and fails on the first read, raising a
   SysErr that carries no path where openIn would have raised IO.Io with one.
   Attach the path here, so that every diagnostic about a proof file says which
   file it was about. *)
fun readFile "-" = TextIO.inputAll TextIO.stdIn
  | readFile path =
      let
        val stream = TextIO.openIn path
        fun reraise (exn as IO.Io _) = raise exn
          | reraise exn =
              raise IO.Io {name = path, function = "inputAll", cause = exn}
      in
        (TextIO.inputAll stream before TextIO.closeIn stream)
          handle exn => (TextIO.closeIn stream; reraise exn)
      end;

fun run args =
  let
    fun options ["--help"] _ = (usage TextIO.stdOut; OS.Process.exit OS.Process.success)
      | options ["-h"] _ = (usage TextIO.stdOut; OS.Process.exit OS.Process.success)
      | options ("--fuel" :: n :: rest) _ =
          (case CpcParser.integer n of
             SOME fuel => if fuel >= 0 then options rest fuel else error "fuel must be nonnegative"
           | NONE => error "fuel must be a nonnegative integer")
      | options [path] fuel =
          if String.isPrefix "-" path andalso path <> "-" then error ("unknown option " ^ path)
          else (path, fuel)
      | options _ _ = (usage TextIO.stdErr; error "expected one proof file");
    val (path, fuel) = options args 10000;
    val budget = CPC.runtime_nat fuel;
    val (assumptions, commands) = CpcParser.parse budget (readFile path);
  in
    case CPC.p_checker_is_refutation budget assumptions commands of
      SOME true => report "correct" 0w0
    | SOME false => error "proof is not a refutation"
    | NONE => incomplete "fuel exhausted; increase --fuel"
  end;

fun main () = run (CommandLine.arguments ())
  handle CpcSexp.Error message => error message
       | CpcParser.Fuel => incomplete "fuel exhausted while reading terms; increase --fuel"
       | IO.Io {name, function, cause} => error (function ^ " " ^ name ^ ": " ^ General.exnMessage cause)
       | exn => error (General.exnMessage exn);
end;

fun main () = Iogos.main ();
