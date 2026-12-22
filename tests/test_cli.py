import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

import pytest

from smallprint.cli import main

ECHO = "import sys; sys.stdout.write(sys.stdin.read())"


def script(tmp_path, code):
    path = tmp_path / "tool with space.py"
    path.write_text(code)
    return str(path)


def run(capsys, *argv):
    code = main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_stdin_command(capsys):
    code, out, _ = run(capsys, "--only", "inline-not,table-cell", "--", sys.executable, "-c", ECHO)
    assert code == 0 and "must 2/2" in out


def test_file_placeholder(capsys, tmp_path):
    tool = script(tmp_path, "import sys; print(open(sys.argv[1], encoding='utf-8').read())")
    code, out, _ = run(capsys, "--only", "inline-not", "--", sys.executable, tool, "{file}")
    assert code == 0, out


def test_url_placeholder(capsys, tmp_path):
    tool = script(tmp_path, "import sys, urllib.request as u; print(u.urlopen(sys.argv[1]).read().decode())")
    code, out, _ = run(capsys, "--only", "inline-not", "--", sys.executable, tool, "{url}")
    assert code == 0, out


@pytest.mark.skipif(sys.platform == "win32", reason="uses a POSIX shell line")
def test_shell_line(capsys):
    code, out, _ = run(capsys, "--only", "inline-not", "cat | sed 's/<strong>not<.strong>//'")
    assert code == 1
    assert "CHANGED" in out and "The deposit is refundable after the first of May" in out


def test_lost_text_sets_the_exit_code_and_allow_clears_it(capsys):
    broken = [sys.executable, "-c",
              "import sys, re; print(re.sub('<table.*?</table>', '', sys.stdin.read(), flags=16))"]
    assert run(capsys, "--only", "table-cell", "--", *broken)[0] == 1
    assert run(capsys, "--only", "table-cell", "--allow", "table-cell", "--", *broken)[0] == 0


def test_hidden_text_fails_only_on_request(capsys):
    echo = [sys.executable, "-c", ECHO]
    assert run(capsys, "--only", "zero-size", "--", *echo)[0] == 0
    assert run(capsys, "--only", "zero-size", "--fail-on", "must,hidden", "--", *echo)[0] == 1


@pytest.mark.parametrize("command, says", [
    (["no-such-program-here"], "could not start"),
    ([sys.executable, "-c", "raise SystemExit('bad option')"], "bad option"),
    (["--timeout", "0.5", "--", sys.executable, "-c", "import time; time.sleep(30)"], "no answer after 0.5 seconds"),
])
def test_a_command_that_never_works(capsys, command, says):
    code, out, err = run(capsys, "--only", "inline-not", *(command if "--" in command else ["--", *command]))
    assert code == 2 and says in err and not out


def test_json_is_printed_even_if_the_command_never_worked(capsys):
    code, out, err = run(capsys, "--json", "--only", "aside", "--", "no-such-program-here")
    assert code == 2 and json.loads(out)["results"][0]["outcome"] == "failed" and err


def test_file_paths_with_spaces_and_no_files_left_behind(capsys, tmp_path, monkeypatch):
    folder = tmp_path / "two words; and more"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    tool = script(tmp_path, "import sys; print(open(sys.argv[1], encoding='utf-8').read())")
    assert run(capsys, "--only", "inline-not", "--", sys.executable, tool, "{file}")[0] == 0
    if os.name == "posix":
        assert run(capsys, "--only", "inline-not", "cat {file} | cat")[0] == 0
    assert list(folder.iterdir()) == []


def test_a_program_with_a_space_in_its_path(capsys, tmp_path):
    tool = tmp_path / "my tool"
    tool.write_text(f"#!{sys.executable}\n{ECHO}\n")
    tool.chmod(0o755)
    assert run(capsys, "--only", "inline-not", "--", str(tool))[0] == 0


def test_output_that_is_not_utf8(capsys):
    code = "import sys; sys.stdout.buffer.write(sys.stdin.read().encode('utf-16'))"
    assert "not UTF-8" in run(capsys, "--only", "aside", "--", sys.executable, "-c", code)[2]


def alive(marker):
    return subprocess.run(["pgrep", "-f", marker], capture_output=True, text=True).stdout.split()


@pytest.mark.skipif(os.name != "posix", reason="process groups")
def test_a_timeout_also_ends_what_the_command_has_started(capsys, tmp_path):
    child = script(tmp_path, "import time; time.sleep(60)")
    started = time.monotonic()
    code, _, err = run(capsys, "--only", "aside", "--timeout", "1", f"'{sys.executable}' '{child}' & sleep 60")
    assert code == 2 and "no answer after 1 seconds" in err
    assert time.monotonic() - started < 10 and not alive(child)


@pytest.mark.skipif(os.name != "posix", reason="process groups")
@pytest.mark.parametrize("sign", [signal.SIGINT, signal.SIGTERM])
def test_stopping_the_run_stops_the_commands(tmp_path, sign):
    tool = script(tmp_path, "import time; time.sleep(60)")
    process = subprocess.Popen([sys.executable, "-m", "smallprint", "--jobs", "4", "--", sys.executable, tool],
                               stderr=subprocess.PIPE,
                               preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))  # as in a terminal
    deadline = time.monotonic() + 15
    while len(alive(tool)) < 5 and time.monotonic() < deadline:  # four of them, and the run itself
        time.sleep(0.05)
    process.send_signal(sign)
    assert process.wait(timeout=10) == 130
    process.stderr.close()
    assert not alive(tool)


def test_pages_that_were_not_read_are_not_listed_as_leaks(capsys):
    out = run(capsys, "--only", "zero-size", "--", sys.executable, "-c", "print('Please wait')")[1]
    assert "NOT READ" in out and "No reader sees this" not in out


def test_the_headings_fit_the_findings(capsys):
    out = run(capsys, "--only", "zero-size", "--", sys.executable, "-c", ECHO)[1]
    assert "No reader sees this. It is in the output.\n\n  LEAKED" in out


def test_the_note_about_the_plain_twin_is_printed(capsys):
    code = "import sys, re; print(re.sub(r'<p>[^<]{0,80}</p>', '', sys.stdin.read()))"
    out = run(capsys, "--only", "blockquote", "--", sys.executable, "-c", code)[1]
    assert "not the only cause" in " ".join(out.split())


def test_json(capsys):
    _, out, _ = run(capsys, "--json", "--only", "zero-size", "--", sys.executable, "-c", ECHO)
    data = json.loads(out)
    assert data["counts"] == {"hidden": {"good": 0, "pages": 1}}
    assert data["results"][0]["outcome"] == "leaked"


def test_list_and_show(capsys):
    assert "cells-glued" in run(capsys, "--list")[1]
    shown = run(capsys, "--show", "details")[1]
    assert "For keeping it:" in shown and "<summary>" in shown


@pytest.mark.parametrize("argv", [[], ["--only", ",", "--", "x"], ["--only", "nope", "--", "x"],
                                  ["--fail-on", "nope", "--", "x"],
                                  ["--allow", "nope", "--", "x"]])
def test_mistakes_are_refused(argv):
    with pytest.raises(SystemExit) as stop:
        main(argv)
    assert stop.value.code == 2


def test_a_layout_puts_the_page_into_a_full_page(capsys):
    code, out, _ = run(capsys, "--layout", "shop", "--only", "inline-not", "--", sys.executable, "-c", ECHO)
    assert code == 0 and "1 page inside a full page (shop)" in out
    code, out, _ = run(capsys, "--layout", "shop", "--only", "inline-not", "--json", "--", sys.executable, "-c", ECHO)
    assert json.loads(out)["results"][0]["layout"] == "shop"
    out = run(capsys, "--layout", "shop", "--show", "inline-not")[1]
    line = int(re.search(r"In line (\d+) of this page\n\n", out)[1])
    assert "deposit is <strong>not" in out.split("of this page\n\n")[1].splitlines()[line - 1]
