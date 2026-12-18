# Local installation

Use an Apple Silicon Mac. Tested on macOS 15.7.4, Python 3.14.0, Apple clang and a modern browser. Other platforms have no validated native build. Install Xcode Command Line Tools and Python 3.14 before starting. Run commands from a clean repository root on an encrypted local disk. Allow several GB for the environment, snapshots and future exports.

    xcode-select -p
    python3.14 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m pip check
    scripts/setup.sh "/path/to/authorised/DartsResearch"
    .venv/bin/python -B tests/check.py
    ./Launch.command

The data path must contain the pinned release files in [DATA_SETUP](DATA_SETUP.md). Setup copies approved files into a private staging directory, verifies hashes and builds sim.c and the first-draw observer using clang -O3 -dynamiclib. It records both local binary hashes. The installer refuses an existing runtime. After a failed installation, inspect and move aside private/installing before retrying. Keep assertions enabled.

The launcher serves both the local desk and the embedded guide from a random loopback port. Stop with Control-C. For this project Mac use the parent Phase16/Launch.command, which uses the existing research environment. No install or data copy is required there.

For offline installation supply approved wheels for these pins with pip install --no-index --find-links /path/to/wheels -r requirements.txt. The release test used local packages from the existing environment, without contacting a registry.

Rollback by stopping the service, preserving the entire private runtime and export, and reopening the original Phase15/Stage2 launcher in the original project. Keep ledgers separate. Never import 16.0 commitments into the older chain or change their implementation labels.

## 16.3 release checks

Install from a fresh checkout and run the setup command above with an authorised data root. The installer uses the relative file list and checksums in configs/private.json, copies the verified register and qualification register, and builds the native engines locally. No personal home directory is hardcoded. A repository checkout alone cannot recreate licensed player histories. Never copy a private ledger into the source tree.

    .venv/bin/python -B tests/fixture163.py
    .venv/bin/python -B Phone/test_gate.py 12

The first command generates a fresh four-model preview with 65,536 structural draws per model. The second uses a test ledger and checks access controls locally. Neither starts a tunnel.

For optional mobile use install cloudflared separately on the Mac. Double-click Phone Access.command for a four-hour session or use the following for twelve hours.

    "./Phone Access.command" --12h

Only type SHARE when you want a temporary external session. The phone has a separate ledger. On an existing installation retain the original outer launchers and their private data locations. Restart after an update and always use the fresh URL. Never point a tunnel directly at the desktop service.
