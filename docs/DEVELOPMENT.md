# Building and testing

Use Ubuntu 26.04 LTS on amd64. The desktop client uses Python 3, PyQt6 and SQLite. The system package dependencies are declared in [build.sh](../build.sh).

## Source layout

| Area | Modules |
| --- | --- |
| KDE UI, dialogs and preferences | gui.py, appearance.py, library_ui.py, snapshot_ui.py |
| Library, SQLite, launch scripts and shortcuts | core.py |
| File analysis and background work | workflow.py, operations.py, icons.py |
| Wine, Proton and graphics | catalog.py, graphics.py |
| Processes and Bubblewrap | processes.py, isolation.py |
| Reports and local compatibility rules | diagnostics.py, repair.py, dependency_rules.py, compatibility_profiles.py |
| Snapshots and archives | snapshots.py, archive_job.py, maintenance.py |

## Build locally

Run from the checkout. Building requires dpkg-deb and does not install anything.

```sh
python3 acceptance_offline.py
./build.sh
dpkg-deb --info dist/windows-app-manager_1.0.2_amd64.deb
dpkg-deb --contents dist/windows-app-manager_1.0.2_amd64.deb
```

Install the resulting file with apt to resolve dependencies. Run the application as a regular user. The published checksum applies to the release artifact, not local rebuilds.

## Desktop tests

Read the test scripts before starting them. Several expect a dedicated X11 session on display :10, particular tools, specific component paths or a working GPU. Use a disposable test account. Do not run these scripts against a personal library.

- **test_core.py** exercises quoting and desktop-file-validate from desktop-file-utils.
- **integration.py** builds sample installers using NSIS and wixl and launches Wine windows.
- **test_wizard.py**, **test_snapshot.py** and **test_diagnostics.py** cover the Qt workflow, recovery and local rules.
- **test_release.py** needs an installed Wine Staging build. **test_offline.py** needs Bubblewrap.
- **test_dx.py** and **test_umu.py** use the Direct3D sample in dxcheck.c and require MinGW, working Vulkan and matching DXVK or GE-Proton installations. Check fixture paths first.

Avoid attaching unredacted logs, prefixes or databases to public issues.

The offline profile in desktop_compat.py matches verified binaries by digest. Run `python3 test_desktop_compat.py` for rule and isolation tests. On Ubuntu, `python3 test_installed_apps.py` additionally checks the Qt profile, SQLite refresh, candidate ordering and diagnostics against a temporary library.

Run `python3 test_display.py` from each target desktop session with Bubblewrap and xdpyinfo installed. It exercises display authorization with networking disabled. The generated script resolves the current session at launch.
