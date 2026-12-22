import json
import sys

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


def test_json(capsys):
    _, out, _ = run(capsys, "--json", "--only", "zero-size", "--", sys.executable, "-c", ECHO)
    data = json.loads(out)
    assert data["counts"] == {"hidden": {"good": 0, "pages": 1}}
    assert data["results"][0]["outcome"] == "leaked"


def test_list_and_show(capsys):
    assert "cells-glued" in run(capsys, "--list")[1]
    shown = run(capsys, "--show", "details")[1]
    assert "For keeping it:" in shown and "<summary>" in shown


@pytest.mark.parametrize("argv", [[], ["--only", "nope", "--", "x"], ["--fail-on", "nope", "--", "x"],
                                  ["--allow", "nope", "--", "x"]])
def test_mistakes_are_refused(argv):
    with pytest.raises(SystemExit) as stop:
        main(argv)
    assert stop.value.code == 2
