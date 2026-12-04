# CMDCR — Cross-Platform Command Launcher

**Version:** 0.1.1
**Language:** Python 3

CMDCR registers programs and scripts as global commands on Windows, Linux, and macOS.
Registered commands get small launcher scripts (`.cmd` on Windows, `.sh` on Linux/macOS)
in the `launchers` directory.

## Requirements

- **Windows:** Windows 10 or Windows 11, Latest stable Python 3 from
  https://www.python.org/downloads/ (enable **Add Python to PATH** during setup)
- **Linux/macOS:** Latest stable Python 3 from
  https://www.python.org/downloads/

Verify Python:

```bash
python3 --version
# or
python --version
```

## Setup

1. Extract this folder somewhere you intend to keep it.
2. Open a terminal in the extracted `CMDCR-Windows-0.1.1` folder.
3. Add CMDCR's launcher directory to your user PATH:

   **Windows:**
   ```cmd
   python cmdcr.py install
   ```

   **Linux/macOS:**
   ```bash
   python3 cmdcr.py install
   # This adds the launchers folder to ~/.bashrc, ~/.zshrc, or ~/.profile.
   # Run `source ~/.bashrc` (or reopen your terminal) to use global commands.
   ```

4. Close and reopen terminal windows after changing PATH.

## Register a global command

Register a program or script by giving its name and full file path:

```bash
# Linux/macOS
python3 cmdcr.py register mytool "/path/to/mytool.sh"
python3 cmdcr.py register claude "/path/to/mytool.exe"
# Windows
cmdcr register mytool "C:\Path\mytool.sh"
cmdcr register claude "C:\Path\mytool.exe"
```

The file can be outside the CMDCR folder. Supported extensions:

- **Windows:** `.exe`, `.com`, `.py`, `.bat`, `.cmd`, `.ps1`
- **Linux/macOS:** `.exe`, `.com`, `.py`, `.sh`

CMDCR checks for an existing registered name and common command/executable conflicts
before creating the launcher.

After registration, invoke the command from any directory:

```bash
mytool --help
deploy production
```

## Manage commands

```bash
cmdcr list
cmdcr info mytool
cmdcr update mytool "/new/path/mytool.sh"
cmdcr remove mytool
```

`unregister` is also accepted as an alias for `remove`.

Removing a command deletes its CMDCR launcher and registry entry only.
**It never deletes the original program or script.**

## Project structure

```text
CMDCR-Windows-0.1.1/
├── cmdcr.py
├── registry.json
├── README.md
├── LICENSE
├── commands/
├── launchers/
└── logs/

- `commands/`: optional location for scripts you want to keep inside CMDCR.
- `launchers/`: generated `.cmd` files (Windows) or `.sh` scripts (Linux/macOS);
  add this folder to PATH using `python cmdcr.py install` (Windows) or
  `python3 cmdcr.py install` (Linux/macOS).
- `logs/`: reserved for future logging support.
- `registry.json`: stores registered command names and absolute paths.
```

## Important notes

- Keep the CMDCR folder in a stable location after setup. Launchers refer to
  `cmdcr.py` relative to their own location.
- If you move the CMDCR folder, run `python cmdcr.py install` again from the new
  location. Remove the old launchers path from your user PATH using
  `python cmdcr.py uninstall` (Windows) before moving, if possible.
- Close and reopen terminal windows after changing PATH.
- CMDCR runs registered programs with the permissions of your account.
  Register only files you trust.
- The conflict check detects common executable PATH conflicts and shell built-ins;
  some command environments may not be fully covered.
- On Linux/macOS, you can also add the launchers directory to your PATH manually
  by adding `export PATH="<launchers-dir>:$PATH"` to your shell profile.

## License

MIT. See [LICENSE](LICENSE).