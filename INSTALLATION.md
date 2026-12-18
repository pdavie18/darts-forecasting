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
