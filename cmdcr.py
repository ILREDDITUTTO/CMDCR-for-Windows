from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REGISTRY_PATH = ROOT / "registry.json"
LAUNCHERS_DIR = ROOT / "launchers"
# Supported extensions per platform
SUPPORTED_WIN = {".exe", ".com", ".py", ".bat", ".cmd", ".ps1"}
SUPPORTED_LINUX = {".exe", ".com", ".py", ".sh"}

# Names that are built into cmd.exe and therefore cannot safely be shadowed.
CMD_BUILTINS = {
    "assoc", "break", "call", "cd", "chcp", "chdir", "cls", "color",
    "copy", "date", "del", "dir", "echo", "endlocal", "erase", "exit",
    "for", "ftype", "goto", "if", "md", "mkdir", "mklink", "move",
    "path", "pause", "popd", "prompt", "pushd", "rd", "rem", "ren",
    "rename", "rmdir", "set", "setlocal", "shift", "start", "time",
    "title", "type", "ver", "verify", "vol",
}

# Bash builtins that should not be shadowed
BASH_BUILTINS = {
    "alias", "bg", "bind", "break", "builtin", "caller", "cd", "command",
    "compgen", "complete", "compopt", "continue", "declare", "dirs",
    "disown", "echo", "enable", "eval", "exec", "exit", "export",
    "false", "fc", "fg", "getopts", "hash", "help", "history", "jobs",
    "kill", "let", "local", "logout", "mapfile", "popd", "printf",
    "pushd", "pwd", "read", "readarray", "readonly", "return", "set",
    "shift", "shopt", "source", "suspend", "test", "times", "trap",
    "true", "type", "typeset", "ulimit", "umask", "unalias", "unset",
    "wait",
}


def load_registry() -> dict:
    try:
        with REGISTRY_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {"version": "0.1.1", "platform": "windows", "commands": []}
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read registry.json: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("commands", []), list):
        raise RuntimeError("Invalid registry.json structure.")
    data.setdefault("version", "0.1.1")
    data.setdefault("platform", "windows")
    data.setdefault("commands", [])
    return data


def save_registry(data: dict) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = REGISTRY_PATH.with_suffix(".json.tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
        f.write("\n")
    temp.replace(REGISTRY_PATH)


def validate_name(name: str) -> None:
    # Restrict names because they become Windows .cmd filenames.
    import re
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,49}", name):
        raise RuntimeError(
            "Invalid command name. Use 1-50 letters, numbers, '-' or '_'; "
            "the first character must be a letter."
        )


def get_entry(data: dict, name: str):
    return next(
        (e for e in data["commands"]
         if e.get("name", "").casefold() == name.casefold()
         and e.get("registered") is True),
        None,
    )


def command_exists(name: str, exclude_own_launcher: bool = False) -> bool:
    if sys.platform == "win32":
        if name.casefold() in CMD_BUILTINS:
            return True
    else:
        if name in BASH_BUILTINS:
            return True
    found = shutil.which(name)
    if not found:
        return False
    if exclude_own_launcher:
        try:
            launcher_path = LAUNCHERS_DIR / f"{name}.cmd"
            if not launcher_path.exists():
                launcher_path = LAUNCHERS_DIR / f"{name}.sh"
            return Path(found).resolve() != launcher_path.resolve()
        except OSError:
            return True
    return True


def make_launcher(name: str) -> Path:
    LAUNCHERS_DIR.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        launcher = LAUNCHERS_DIR / f"{name}.cmd"
        # %~dp0 is the directory containing this launcher. The relative path
        # keeps the launcher working if the whole CMDCR folder is moved.
        content = (
            "@echo off\r\n"
            "setlocal\r\n"
            f'python "%~dp0..\\cmdcr.py" _run "{name}" %*\r\n'
            "exit /b %errorlevel%\r\n"
        )
        launcher.write_text(content, encoding="utf-8", newline="")
    else:
        launcher = LAUNCHERS_DIR / f"{name}.sh"
        # POSIX shell launcher. cmdcr.py lives in the parent directory
        # of the launchers folder; use a robust way to locate it so the
        # launcher keeps working if the whole CMDCR folder is moved.
        content = (
            "#!/bin/sh\n"
            "CMDCR_DIR=\"$(cd \"$(dirname \"$0\")/..\" && pwd)\"\n"
            "exec python3 \"$CMDCR_DIR/cmdcr.py\" _run "
            f"\"{name}\" \"$@\"\n"
        )
        launcher.write_text(content, encoding="utf-8", newline="")
        launcher.chmod(0o755)
    return launcher


def register(name: str, target_text: str, replacing: bool = False) -> None:
    validate_name(name)
    target = Path(target_text).expanduser()
    if not target.is_absolute():
        target = (Path.cwd() / target).resolve()
    else:
        target = target.resolve()

    if not target.is_file():
        raise RuntimeError(f"File not found: {target}")

    # Use platform-appropriate supported extensions
    if sys.platform == "win32":
        supported = SUPPORTED_WIN
    else:
        supported = SUPPORTED_LINUX

    if target.suffix.lower() not in supported:
        raise RuntimeError(
            f"Unsupported file type for {sys.platform}. "
            f"Supported: {', '.join(supported)}"
        )

    data = load_registry()
    existing = get_entry(data, name)
    if existing and not replacing:
        raise RuntimeError(f"'{name}' is already registered in CMDCR.")
    if not existing and command_exists(name):
        raise RuntimeError(
            f"'{name}' already exists as a command or executable. "
            "Choose another name."
        )

    # Do not let a second registered command reuse an existing launcher name.
    if sys.platform == "win32":
        launcher_path = LAUNCHERS_DIR / f"{name}.cmd"
    else:
        launcher_path = LAUNCHERS_DIR / f"{name}.sh"
    if launcher_path.exists() and not existing:
        raise RuntimeError(f"Launcher already exists: {launcher_path}")

    new_entry = {
        "name": name,
        "path": str(target),
        "registered": True,
    }
    if existing:
        data["commands"] = [
            new_entry if e is existing else e for e in data["commands"]
        ]
    else:
        data["commands"].append(new_entry)

    save_registry(data)
    make_launcher(name)
    print(f"[CMDCR] Registered '{name}' -> {target}")
    print(f"[CMDCR] Global launcher: {launcher_path}")


def remove(name: str) -> None:
    data = load_registry()
    entry = get_entry(data, name)
    if entry is None:
        raise RuntimeError(f"'{name}' is not registered.")

    data["commands"] = [
        e for e in data["commands"]
        if not (e.get("name", "").casefold() == name.casefold()
                and e.get("registered") is True)
    ]
    if sys.platform == "win32":
        launcher = LAUNCHERS_DIR / f"{entry['name']}.cmd"
    else:
        launcher = LAUNCHERS_DIR / f"{entry['name']}.sh"
    # Only remove the launcher generated for this registered command.
    if launcher.is_file():
        launcher.unlink()
    save_registry(data)
    print(f"[CMDCR] Removed command '{name}'.")
    print("[CMDCR] Original program/script was not deleted.")


def list_commands() -> None:
    data = load_registry()
    entries = [e for e in data["commands"] if e.get("registered") is True]
    if not entries:
        print("No commands registered.")
        return
    print("Registered global commands:")
    for e in entries:
        print(f"  {e.get('name', '?'):<20} {e.get('path', '')}")


def show_info(name: str) -> None:
    entry = get_entry(load_registry(), name)
    if entry is None:
        raise RuntimeError(f"'{name}' is not registered.")
    print(f"Name: {entry['name']}")
    print(f"Path: {entry['path']}")
    print(f"Exists: {Path(entry['path']).is_file()}")
    if sys.platform == "win32":
        print(f"Launcher: {LAUNCHERS_DIR / (entry['name'] + '.cmd')}")
    else:
        print(f"Launcher: {LAUNCHERS_DIR / (entry['name'] + '.sh')}")


def install_path() -> None:
    target = str(LAUNCHERS_DIR.resolve())

    if sys.platform == "win32":
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, "Environment", 0,
            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE
        )
        try:
            try:
                current, value_type = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                current, value_type = "", winreg.REG_EXPAND_SZ

            parts = [p.strip() for p in current.split(";") if p.strip()]
            normalized = {os.path.normcase(os.path.expandvars(p.rstrip("\\/"))) for p in parts}
            target_norm = os.path.normcase(target.rstrip("\\/"))
            if target_norm in normalized:
                print("[CMDCR] launchers folder is already in your user PATH.")
                return

            updated = ";".join(parts + [target])
            if value_type not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
                value_type = winreg.REG_EXPAND_SZ
            winreg.SetValueEx(key, "Path", 0, value_type, updated)
        finally:
            winreg.CloseKey(key)

        print("[CMDCR] Added launchers folder to your user PATH.")
        print("[CMDCR] Close and reopen CMD/PowerShell to use global commands.")
    else:
        # On Linux/macOS, add the launchers folder to PATH via the shell profile.
        home = Path.home()
        profile_files = [home / ".bashrc", home / ".profile", home / ".zshrc"]
        profile_file = None
        for candidate in profile_files:
            if candidate.exists():
                profile_file = candidate
                break
        if profile_file is None:
            profile_file = home / ".bashrc"

        export_line = f'export PATH="{target}:$PATH"\n'

        if profile_file.exists():
            existing = profile_file.read_text(encoding="utf-8")
            if target in existing:
                print(f"[CMDCR] {target} is already in your PATH ({profile_file}).")
                return
            with profile_file.open("a", encoding="utf-8") as f:
                f.write("\n# CMDCR launchers\n")
                f.write(export_line)
        else:
            profile_file.parent.mkdir(parents=True, exist_ok=True)
            profile_file.write_text(
                "# CMDCR launchers\n" + export_line,
                encoding="utf-8",
            )

        print(f"[CMDCR] Added launchers folder to your PATH in {profile_file}.")
        print("[CMDCR] Run 'source ~/.bashrc' (or reopen your terminal) to use global commands.")


def uninstall_path() -> None:
    target = str(LAUNCHERS_DIR.resolve())

    if sys.platform == "win32":
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, "Environment", 0,
            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE
        )
        try:
            try:
                current, value_type = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                print("[CMDCR] No user PATH value found.")
                return
            target_norm = os.path.normcase(target.rstrip("\\/"))
            parts = [
                p.strip() for p in current.split(";")
                if p.strip()
                and os.path.normcase(os.path.expandvars(p.strip()).rstrip("\\/")) != target_norm
            ]
            winreg.SetValueEx(key, "Path", 0, value_type, ";".join(parts))
        finally:
            winreg.CloseKey(key)
        print("[CMDCR] Removed launchers folder from your user PATH.")
    else:
        home = Path.home()
        profile_files = [home / ".bashrc", home / ".profile", home / ".zshrc"]
        found = False
        for profile_file in profile_files:
            if not profile_file.exists():
                continue
            lines = profile_file.read_text(encoding="utf-8").splitlines()
            marker = False
            new_lines = []
            for line in lines:
                if line.strip() == "# CMDCR launchers":
                    marker = True
                    continue
                if marker and line.strip().startswith("export PATH=") and target in line:
                    continue
                if marker and not line.strip().startswith("export PATH="):
                    marker = False
                new_lines.append(line)
            content = "\n".join(new_lines).rstrip() + "\n"
            profile_file.write_text(content, encoding="utf-8")
            found = True

    print("[CMDCR] Removed launchers folder from your PATH.")
    print("[CMDCR] Existing registered launcher files were not deleted.")


def execute(name: str, args: list[str]) -> int:
    entry = get_entry(load_registry(), name)
    if entry is None:
        print(f"[CMDCR] ERROR: '{name}' is not registered.")
        return 2

    target = Path(entry.get("path", ""))
    if not target.is_file():
        print(f"[CMDCR] ERROR: Registered file is missing: {target}")
        return 2

    ext = target.suffix.lower()
    if sys.platform == "win32":
        if ext in {".exe", ".com"}:
            command = [str(target), *args]
        elif ext == ".py":
            command = [sys.executable, str(target), *args]
        elif ext in {".bat", ".cmd"}:
            command = ["cmd.exe", "/d", "/c", str(target), *args]
        elif ext == ".ps1":
            command = ["powershell.exe", "-NoProfile", "-File", str(target), *args]
        else:
            print(f"[CMDCR] ERROR: Unsupported file type: {ext}")
            return 2
    else:
        # Linux/macOS: handle .exe/.com as native binaries, .py as python, .sh as shell
        if ext in {".exe", ".com"}:
            command = [str(target), *args]
        elif ext == ".py":
            command = [sys.executable, str(target), *args]
        elif ext == ".sh":
            command = ["/bin/sh", str(target), *args]
        else:
            print(f"[CMDCR] ERROR: Unsupported file type: {ext}")
            return 2

    try:
        return subprocess.run(command, check=False).returncode
    except OSError as exc:
        print(f"[CMDCR] ERROR: Could not start '{name}': {exc}")
        return 1


def build_parser() -> argparse.ArgumentParser:
    if sys.platform == "win32":
        description = "CMDCR — register and launch global Windows commands."
        path_help = "Path to .exe, .com, .py, .bat, .cmd or .ps1"
    else:
        description = "CMDCR — register and launch global commands."
        path_help = "Path to .exe, .com, .py or .sh"

    parser = argparse.ArgumentParser(
        prog="cmdcr",
        description=description
    )

    sub = parser.add_subparsers(dest="action")

    p = sub.add_parser("register", help="Register a file as a global command")
    p.add_argument("name")
    p.add_argument("path", help=path_help)

    p = sub.add_parser("remove", aliases=["unregister"], help="Remove a registered command")
    p.add_argument("name")

    sub.add_parser("list", help="List registered commands")

    p = sub.add_parser("info", help="Show details about a registered command")
    p.add_argument("name")

    p = sub.add_parser("update", help="Change the file used by a registered command")
    p.add_argument("name")
    p.add_argument("path")

    sub.add_parser("install", help="Add CMDCR launchers folder to your user PATH")
    sub.add_parser("uninstall", help="Remove CMDCR launchers folder from your user PATH")

    return parser


def main() -> int:
    # Private launcher entry point: `greet arg1 arg2`
    if len(sys.argv) >= 3 and sys.argv[1] == "_run":
        return execute(sys.argv[2], sys.argv[3:])

    parser = build_parser()
    if len(sys.argv) == 1:
        parser.print_help()
        return 0

    args = parser.parse_args()
    try:
        if args.action == "register":
            register(args.name, args.path)
        elif args.action in {"remove", "unregister"}:
            remove(args.name)
        elif args.action == "list":
            list_commands()
        elif args.action == "info":
            show_info(args.name)
        elif args.action == "update":
            register(args.name, args.path, replacing=True)
        elif args.action == "install":
            install_path()
        elif args.action == "uninstall":
            uninstall_path()
        else:
            parser.print_help()
        return 0
    except (RuntimeError, OSError, KeyError) as exc:
        print(f"[CMDCR] ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
