#!/usr/bin/env python3
"""Compile the exported CPC core once, then link the reader and CLI with it."""

import argparse
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import sys


def ml_string(value):
    # ML decimal escapes represent bytes, including UTF-8 in filesystem paths.
    return '"' + ''.join(chr(b) if 32 <= b < 127 and b not in (34, 92)
                         else f'\\{b:03d}' for b in str(value).encode()) + '"'


def digest(paths):
    result = hashlib.sha256()
    for path in paths:
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                result.update(chunk)
    return result.hexdigest()


def run(command):
    # A cancelled build must not leave a compiler consuming memory in the
    # background. Poly/ML and polyc's linker children share this process group.
    process = subprocess.Popen(command, start_new_session=True)
    try:
        status = process.wait()
        if status:
            raise subprocess.CalledProcessError(status, command)
    except BaseException:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ml_home', type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    build = here.parents[1] / 'build'
    poly = args.ml_home / 'poly'
    polyc = args.ml_home / 'polyc'
    core = build / 'cpc.ML'
    state = build / 'cpc.state'
    key_file = build / 'cpc.state.sha256'
    key = digest([core, poly])
    compiler = [str(poly), '-q', '--error-exit', '--gcthreads', '2']
    # --use enters the ML shell after loading the driver and waits for input
    # when run from a terminal. --script exits after compilation instead.

    if not state.exists() or not key_file.exists() or key_file.read_text().strip() != key:
        print('Compiling the exported CPC core ...', flush=True)
        pending = build / 'cpc.state.new'
        source = build / 'Compile_Core.ML'
        source.write_text(f'use {ml_string(core)};\n'
                          f'PolyML.SaveState.saveState {ml_string(pending)};\n')
        run([*compiler, '--script', str(source)])
        pending.replace(state)
        key_file.write_text(key + '\n')
    else:
        print('Reusing the compiled CPC core.', flush=True)

    print('Compiling the CPC frontend ...', flush=True)
    frontend = build / 'Frontend.ML'
    frontend.write_text(''.join(path.read_text() + '\n' for path in
                               [build / 'Syntax.ML', here / 'Sexp.ML',
                                here / 'Parser.ML', here / 'Main.ML']))
    obj = build / 'iogos.o'
    driver = build / 'Compile_Frontend.ML'
    driver.write_text(f'PolyML.SaveState.loadState {ml_string(state)};\n'
                      f'use {ml_string(frontend)};\n'
                      f'PolyML.export ({ml_string(obj)}, main);\n')
    run([*compiler, '--script', str(driver)])
    pending_executable = build / 'iogos.new'
    print('Linking the checker ...', flush=True)
    run([str(polyc), '-o', str(pending_executable), str(obj)])
    pending_executable.replace(build / 'iogos')
    print(f'Built {build / "iogos"}', flush=True)


if __name__ == '__main__':
    def stop(signum, _frame):
        sys.exit(128 + signum)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    main()
