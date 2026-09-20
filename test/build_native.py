#!/usr/bin/env python3
"""Test native builds with open stdin: python3 test/build_native.py ML_HOME."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class NativeBuildTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='iogos build ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.runtime = self.root / 'Cpc/Runtime'
        self.runtime.mkdir(parents=True)
        self.build = self.root / 'build'
        self.build.mkdir()
        self.helper = self.runtime / 'build_native.py'
        shutil.copyfile(ROOT / 'Cpc/Runtime/build_native.py', self.helper)
        # Include a compiler warning, like the generated checker does.
        (self.build / 'cpc.ML').write_text('fun coreMessage true = "core";\n')
        (self.build / 'Syntax.ML').write_text('val suffix = " frontend";\n')
        for name in ('Sexp.ML', 'Parser.ML'):
            (self.runtime / name).write_text('')
        (self.runtime / 'Main.ML').write_text(
            'fun main () = print (coreMessage true ^ suffix ^ "\\n");\n')

    def compile(self, success=True):
        # communicate() would close stdin and hide the interactive-shell bug.
        # A file for output avoids filling a pipe while waiting for the build.
        with tempfile.TemporaryFile(mode='w+') as output:
            with subprocess.Popen([sys.executable, str(self.helper), str(self.ml_home)],
                                  stdin=subprocess.PIPE, stdout=output,
                                  stderr=subprocess.STDOUT) as process:
                try:
                    status = process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=15)
                    output.seek(0)
                    self.fail('Build did not finish with stdin open:\n' + output.read())
            output.seek(0)
            log = output.read()
        if success:
            self.assertEqual(status, 0, log)
        else:
            self.assertNotEqual(status, 0, log)
        return log

    def check_executable(self, expected='core frontend\n'):
        result = subprocess.run([str(self.build / 'iogos')], capture_output=True,
                                text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout), (0, expected), result.stderr)

    def test_cold_and_cached_build_with_open_stdin(self):
        log = self.compile()
        self.assertIn('Compiling the exported CPC core', log)
        self.check_executable()
        state_time = (self.build / 'cpc.state').stat().st_mtime_ns
        (self.build / 'Syntax.ML').write_text('val suffix = " rebuilt frontend";\n')
        log = self.compile()
        self.assertIn('Reusing the compiled CPC core', log)
        self.assertEqual((self.build / 'cpc.state').stat().st_mtime_ns, state_time)
        self.check_executable('core rebuilt frontend\n')

    def test_compile_errors_preserve_executable(self):
        self.compile()
        executable = (self.build / 'iogos').read_bytes()
        for source in (self.build / 'cpc.ML', self.runtime / 'Main.ML'):
            with self.subTest(source=source.name):
                original = source.read_text()
                source.write_text('val broken : int = "type error";\n')
                try:
                    self.compile(success=False)
                    self.assertEqual((self.build / 'iogos').read_bytes(), executable)
                    self.check_executable()
                finally:
                    source.write_text(original)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ml_home', type=Path)
    args, remaining = parser.parse_known_args()
    NativeBuildTests.ml_home = args.ml_home.resolve()
    unittest.main(argv=[sys.argv[0], *remaining])
