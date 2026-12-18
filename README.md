<p align="center"><img src="icon.svg" width="96" alt="Windows App Manager icon"></p>

# Windows App Manager

**English** | [Русский](README.ru.md) · [Руководство](docs/USER_GUIDE.ru.md) · [Development](docs/DEVELOPMENT.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)

**Launch Windows apps from the KDE menu.** Keep a separate Wine environment for each program, try a different runner for one game and restore a snapshot if an update breaks it.

[Download DEB 1.1.1](https://github.com/ginginohf/windows-app-manager/releases/download/v1.1.1/windows-app-manager_1.1.1_amd64.deb) · [SHA-256](https://github.com/ginginohf/windows-app-manager/releases/download/v1.1.1/SHA256SUMS) · [Release notes](https://github.com/ginginohf/windows-app-manager/releases/tag/v1.1.1)

![Windows App Manager with a sample Wine library in KDE Plasma](docs/screenshots/tiles.png)

## Install on Ubuntu 26.04 LTS

Built for **amd64 and KDE Plasma**. Download the DEB and SHA256SUMS to the same folder. Open a terminal there and verify the checksum before installing.

```sh
sha256sum -c SHA256SUMS && sudo apt install ./windows-app-manager_1.1.1_amd64.deb
```

Open **Windows App Manager** from the application menu. The default language is Russian. For English, select **Настройки → Язык → English**, click **OK** and restart the manager. Some dialogs remain in Russian.

## What can you do?

- **Choose where drive C lives.** When adding an EXE or MSI, pick a mounted drive or folder and check available space. Keep the Windows installer on C: to install into the selected location. Existing apps stay where they are.
- **Install or reuse an app.** Drop an EXE or MSI into the window. For an existing folder, select its main EXE. The original files stay in place.
- **Launch without the manager.** Create KDE shortcuts and use the Dolphin action for Windows installers. Existing shell scripts and desktop launchers are supported.
- **Try another runtime.** Switch between Wine builds or launch GE-Proton through a separately installed UMU Launcher. Choose DXVK, VKD3D-Proton or WineD3D for individual apps.
- **Investigate failed launches.** Review DLL imports and logs, confirm suggested fixes and export TXT or JSON reports.
- **Recover a working setup.** Snapshot a managed prefix before changes. Copy external game files and saves separately.

![List view with application shortcuts](docs/screenshots/library.png)

## Scope and safety

Wine prefixes separate settings but do not protect personal files. Only run software you trust. Optional Bubblewrap restrictions apply to supported Wine launches on X11. Downloads, some Winetricks operations and initial Proton setup may require a network connection.

On Ubuntu 26.04 with NVIDIA graphics, we verified isolated display access on KDE Wayland via XWayland and in an X11 RDP session. AMD, Intel and DirectX 12 games have not been independently verified.

## Build and uninstall

Run `./build.sh` on Ubuntu to create the DEB in `dist/`. See the [development notes](docs/DEVELOPMENT.md) for test requirements. To uninstall the manager, run `sudo apt remove windows-app-manager`. Your library remains in your user account.

## License

The project's original code and documentation are available under the [MIT License](LICENSE). Dependencies retain their own licenses. The DEB depends on the system [PyQt6](https://pypi.org/project/PyQt6/) package (GPLv3 or commercial), Wine and other tools. It does not bundle them.
