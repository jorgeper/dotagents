"""Inspect fresh CLI inventories without sending a prompt or installing a plugin."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading


TIMEOUT = 30
REVIEW = "mattpocock-skills:code-review"
INSTALL = {
    "claude": "claude plugin install mattpocock-skills@claude-plugins-official",
    "codex": "codex plugin marketplace add mattpocock/skills; codex plugin add mattpocock-skills@mattpocock",
    "copilot": "copilot plugin marketplace add mattpocock/skills; copilot plugin install mattpocock-skills@mattpocock",
}


def run(agent, *args, data=b""):
    # Never echo CLI output: initialization can include account details.
    return subprocess.run([shutil.which(agent), *args], input=data, capture_output=True,
                          check=True, timeout=TIMEOUT).stdout


def message(**fields):
    return (json.dumps(fields) + "\n").encode()


def claude(_home):
    request = message(type="control_request", request_id="1", request={"subtype": "initialize"})
    out = run("claude", "-p", "--verbose", "--no-session-persistence",
              "--output-format", "stream-json", "--input-format", "stream-json", data=request)
    for line in out.splitlines():
        reply = json.loads(line)
        if reply.get("type") == "control_response" and reply["response"]["request_id"] == "1":
            return {c["name"] for c in reply["response"]["response"]["commands"]}
    raise ValueError("no Claude inventory")


def codex(home):
    # Keep stdin open until skills/list returns. Closing it after writing cancels pending calls.
    with subprocess.Popen([shutil.which("codex"), "app-server", "--listen", "stdio://"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        timer = threading.Timer(TIMEOUT, proc.kill)
        timer.start()
        try:
            proc.stdin.write(message(id=1, method="initialize",
                                     params={"clientInfo": {"name": "dotagents", "version": "1"}}))
            proc.stdin.flush()
            for line in proc.stdout:
                reply = json.loads(line)
                if reply.get("id") == 1:
                    if "error" in reply:
                        raise ValueError("Codex initialization failed")
                    proc.stdin.write(message(method="initialized", params={}))
                    proc.stdin.write(message(id=2, method="skills/list", params={"cwds": [os.getcwd()]}))
                    proc.stdin.flush()
                elif reply.get("id") == 2:
                    skills = reply["result"]["data"][0]["skills"]
                    return {s["name"] for s in skills if s["enabled"] and
                            (Path(s["path"]).parent.parent == home / ".agents" / "skills"
                             or (s["name"] == REVIEW and "mattpocock-skills" in Path(s["path"]).parts))}
            raise ValueError("no Codex inventory")
        finally:
            try:
                proc.stdin.close()
                proc.wait()
            finally:
                timer.cancel()


def copilot(home):
    rules = home / ".copilot" / "copilot-instructions.md"
    instructions = json.loads(run("copilot", "instruction", "list", "--json"))
    if not any(i.get("sourcePath") and Path(i["sourcePath"]) == rules and not i["defaultDisabled"]
               for i in instructions):
        print("CHECK      copilot: global instructions not discovered or disabled")
        return None
    names = set()
    for skill in json.loads(run("copilot", "skill", "list", "--json")):
        if not skill["enabled"]:
            continue
        path = Path(skill["path"])
        if path.parent == home / ".agents" / "skills":
            names.add(skill["name"])
        if skill["source"] == "plugin" and "mattpocock-skills" in path.parts and skill["name"] == "code-review":
            names.add(REVIEW)
    return names


def plugin_state(agent):
    args = [agent, "plugin", "list", "--json"]
    if agent == "codex":
        args.extend(["--marketplace", "mattpocock"])
    plugins = json.loads(run(*args))
    if agent == "codex":
        plugins = plugins["installed"]
    if not isinstance(plugins, list):
        raise ValueError("unexpected plugin list")
    for plugin in plugins:
        name = plugin["id"].split("@")[0] if agent == "claude" else plugin["name"]
        if name == "mattpocock-skills":
            return "enabled" if plugin["enabled"] else "disabled"
    return "missing"


def check(agent, inventory, home, expected):
    if not shutil.which(agent):
        print(f"skip       {agent}: not on PATH")
        return True
    folder = {"codex": "CODEX_HOME", "claude": "CLAUDE_CONFIG_DIR", "copilot": "COPILOT_HOME"}[agent]
    if folder in os.environ and Path(os.environ[folder]) != home / ("." + agent):
        print(f"CHECK      {agent}: {folder} points outside the standard installation")
        return False
    try:
        names = inventory(home)
        if names is None:
            return False
        absent = expected - names
        if absent:
            print(f"CHECK      {agent}: skills not visible: {', '.join(sorted(absent))}")
        if REVIEW not in names:
            state = plugin_state(agent)
            print(f"CHECK      {agent}: Matt Pocock's code-review not visible (plugin {state})")
            if state == "missing":
                print(f"           To install (skip an existing marketplace): {INSTALL[agent]}")
            return False
        if not absent:
            print(f"ok         {agent}: {len(expected)} dotagents skills and Matt Pocock's code-review visible")
        return not absent
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, IndexError, AttributeError) as err:
        print(f"UNKNOWN    {agent}: inventory failed ({type(err).__name__}); check the CLI before installing anything")
        return False


def strays(home, expected):
    """Skills an agent has that dotagents did not put there, by the folder they are in."""
    found = {}
    for folder in (".claude", ".agents"):
        root = home / folder / "skills"
        names = {p.parent.name for p in root.glob("*/SKILL.md")} - expected if root.is_dir() else set()
        if names:
            found[folder] = names
    return found


def newest_release(clone):
    tags = subprocess.run(["git", "-C", str(clone), "tag", "--list", "v*"], capture_output=True, text=True,
                          check=True, timeout=TIMEOUT).stdout.split()
    versions = [tuple(int(n) for n in t[1:].split(".")) for t in tags
                if t[1:].replace(".", "").isdigit() and t.count(".") == 2]
    return "v" + ".".join(str(n) for n in max(versions)) if versions else None


def machine(home, clone, expected):
    """What a refresh would settle. These lines inform; they do not fail the check."""
    state = home / ".config" / "dotagents" / "version"
    has = state.read_text(encoding="utf-8").strip() if state.is_file() else ""
    if has.startswith(("the checkout", "main at")):
        print(f"note       this machine has {has}, not a release")
    elif clone:
        try:
            newest = newest_release(clone)
            if newest and has.startswith("the release") and has.split()[2].rstrip(",") != newest:
                print(f"note       this machine has {has.split()[2].rstrip(',')}; the newest release in the clone is {newest}")
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    found = strays(home, expected)
    for folder, names in sorted(found.items()):
        other = ".agents" if folder == ".claude" else ".claude"
        only = names - found.get(other, set())
        where = "Claude Code" if folder == ".claude" else "Codex and Copilot CLI"
        print(f"note       {where} has skills that are not from dotagents: {', '.join(sorted(names))}")
        if only:
            print(f"           only there, so the other agents lack them: {', '.join(sorted(only))}")


def main(home, clone=None):
    expected = {p.parent.name for p in Path(__file__).resolve().parent.glob("skills/*/SKILL.md")}
    machine(home, clone, expected)
    # A project's own commands must not stand in for the global copies.
    state = home / ".config" / "dotagents"
    os.chdir(state if state.is_dir() else home)
    results = [check(agent, inventory, home, expected)
               for agent, inventory in (("claude", claude), ("codex", codex), ("copilot", copilot))]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None))
