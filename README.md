# CMDCR — Windows Edition

**Version:** 0.1.1  
**Language:** Python 3

CMDCR registers programs and scripts as global commands in Windows. Registered commands get small `.cmd` launchers in the `launchers` directory.

## Requirements

- Windows 10 or Windows 11
- Latest stable Python 3 from https://www.python.org/downloads/
- During Python setup, enable **Add Python to PATH**

Verify Python:

```cmd
python --version
```

## Setup

1. Extract this folder somewhere you intend to keep it.
2. Open CMD in the extracted `CMDCR-Windows-0.1.1` folder.
3. Add CMDCR's launcher directory to your user PATH:

```cmd
python cmdcr.py install
```

4. Close and reopen CMD or PowerShell.

The install command changes only your **user PATH** and does not require administrator rights. It does not use `setx`.

## Register a global command

Register a program or script by giving its name and full file path:

```cmd
cmdcr register claude "C:\Program Files\Claude\claude.exe"
cmdcr register mytool "D:\Company Tools\mytool.py"
cmdcr register deploy "D:\Scripts\deploy.ps1"
```

The file can be outside the CMDCR folder. Supported extensions:

- `.exe` and `.com`
- `.py`
- `.bat` and `.cmd`
- `.ps1`

CMDCR checks for an existing registered name and common Windows command/executable conflicts before creating the launcher.

After registration, invoke the command from any directory:

```cmd
claude --version
mytool --help
deploy production
```

## Manage commands

```cmd
cmdcr list
cmdcr info mytool
cmdcr update mytool "D:\NewLocation\mytool.py"
cmdcr remove mytool
```

`unregister` is also accepted as an alias for `remove`.

Removing a command deletes its CMDCR launcher and registry entry only. **It never deletes the original program or script.**

## Project structure

```text
CMDCR-Windows-0.1.1/
├── cmdcr.py
├── registry.json
├── config.json
├── README.md
├── LICENSE
├── commands/
├── launchers/
└── logs/
```

- `commands/`: optional location for scripts you want to keep inside CMDCR.
- `launchers/`: generated `.cmd` files; add this folder to PATH using `python cmdcr.py install`.
- `logs/`: reserved for future logging support.
- `registry.json`: stores registered command names and absolute paths.

## Important notes

- Keep the CMDCR folder in a stable location after setup. Launchers refer to `cmdcr.py` relative to their own location.
- If you move the CMDCR folder, run `python cmdcr.py install` again from the new location. Remove the old launchers path from your user PATH using `python cmdcr.py uninstall` before moving, if possible.
- Close and reopen terminal windows after changing PATH.
- CMDCR runs registered programs with the permissions of your Windows account. Register only files you trust.
- The conflict check detects common executable PATH conflicts and CMD built-ins; Windows has several command environments, so it cannot detect every possible alias, function, or shell-specific command.
- This is the Windows edition. Linux/macOS support is planned separately.

## License

MIT. See [LICENSE](LICENSE).
