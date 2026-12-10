"""check_running.py: is a long-running Python script still alive?

The watcher-style jobs (Outlook Mail Watcher) never finish, so a
Scheduled Task runs this every 30 minutes through report.py instead.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "reporter"))

import check_running  # noqa: E402

WATCHER = {"ProcessId": 21360,
           "CommandLine": '"C:\\Python313\\pythonw.exe" "C:\\x\\Outlook Mail Digest\\mail_watch.py"'}
# the check's own chain names the script too, and must never count as "it is running"
REPORTER = {"ProcessId": 500,
            "CommandLine": "pythonw.exe C:\\lw\\reporter\\report.py outlook-mail-watcher "
                           "--url http://127.0.0.1:7090 -- pythonw.exe "
                           "C:\\lw\\reporter\\check_running.py mail_watch.py"}
CHECKER = {"ProcessId": 501,
           "CommandLine": "pythonw.exe C:\\lw\\reporter\\check_running.py mail_watch.py"}
OTHER = {"ProcessId": 7, "CommandLine": "python.exe app.py"}
NO_CMDLINE = {"ProcessId": 8, "CommandLine": None}     # another user's process


def test_finds_the_watcher():
    found = check_running.matching("mail_watch.py", [OTHER, WATCHER, NO_CMDLINE])
    assert [p["ProcessId"] for p in found] == [21360]


def test_the_check_itself_does_not_count():
    assert check_running.matching("mail_watch.py", [REPORTER, CHECKER, OTHER]) == []


def test_running_exits_0_and_says_which_process(capsys):
    code = check_running.main(["mail_watch.py"], lister=lambda: [CHECKER, WATCHER])
    assert code == 0
    assert "21360" in capsys.readouterr().out


def test_not_running_exits_1(capsys):
    code = check_running.main(["mail_watch.py"], lister=lambda: [REPORTER, OTHER])
    assert code == 1
    assert "not running" in capsys.readouterr().out


def test_a_failed_process_list_is_not_a_pass(capsys):
    def broken():
        raise OSError("powershell missing")
    assert check_running.main(["mail_watch.py"], lister=broken) == 2
    assert "could not list" in capsys.readouterr().out
