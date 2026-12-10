"""Is a long-running Python script still alive? Exit 0 if yes, 1 if not.

For watcher-style jobs that start at log-on and never finish (the Outlook
Mail Watcher), so they can never report "I finished". A Scheduled Task runs
this every 30 minutes through report.py instead:

    pythonw report.py outlook-mail-watcher --url http://127.0.0.1:7090
            -- pythonw check_running.py mail_watch.py

so the dashboard hears "still running" (Passing), "it died" (Failed), or
nothing at all when the PC is off (Overdue).

Standard library only, like report.py. Runs without a console window:
start it with pythonw.exe, and the process list is read through PowerShell
with CREATE_NO_WINDOW, so nothing flashes on screen every half hour.
"""
import base64
import json
import os
import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000

# The checking chain names the script too (on its own command line, and on
# report.py's) - those must never count as "the watcher is running".
OUR_OWN = ("check_running.py", "report.py")

# Every Python process with its command line, as JSON.
LIST_PYTHON = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%' or Name = 'py.exe'\" | "
               "Select-Object ProcessId, CommandLine | ConvertTo-Json -Compress")


def python_processes():
    """[{ProcessId, CommandLine}, ...] for every Python process right now."""
    # -EncodedCommand, not -Command: the filter's double quotes get mangled
    # on the way through the Windows command line, and Get-CimInstance then
    # reads the loose words as a computer name ("service does not exist").
    encoded = base64.b64encode(LIST_PYTHON.encode("utf-16-le")).decode("ascii")
    done = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=60, creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    if done.returncode != 0:
        raise OSError(done.stderr.decode("utf-8", errors="replace").strip()
                      or f"powershell exited {done.returncode}")
    text = done.stdout.decode("utf-8", errors="replace").strip()
    if not text:
        return []
    found = json.loads(text)
    return found if isinstance(found, list) else [found]   # one process = no list


def matching(text, processes):
    """The processes running `text` - not counting this check's own chain."""
    return [p for p in processes
            if p.get("CommandLine") and text in p["CommandLine"]
            and not any(own in p["CommandLine"] for own in OUR_OWN)]


def main(argv=None, lister=python_processes):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print("usage: check_running.py <part of the script's command line>")
        return 2
    text = argv[0]
    try:
        found = matching(text, lister())
    except Exception as exc:              # a check that cannot look must not pass
        print(f"could not list processes: {exc}")
        return 2
    if found:
        pids = ", ".join(str(p["ProcessId"]) for p in found)
        print(f"{text} is running (pid {pids})")
        return 0
    print(f"{text} is not running")
    return 1


if __name__ == "__main__":
    sys.exit(main())
