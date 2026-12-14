"""Desktop compatibility hints. Inspection never executes the selected file."""
import re
import subprocess

MISA_SETUP = 'ac58dabe476258f48478ce1c62b8c0a40e58eba7d33477754c61c500e5b48d73'
MISA_APP = '36b0a71c8f7a37ba0fed7e1d9561061cb9e4ea6c7f6e74d1fac8e6799036e4c8'
MISA_FILES = {MISA_SETUP, MISA_APP}
WPF_VERBS = ('dotnet48', 'win10', 'arial', 'times', 'wpf_desktop')
WPF_LABEL = 'WPF • шрифты, программная отрисовка и совместимость X11 / RDP'


def requirements(exe, digest, imports):
    if digest in MISA_FILES:
        return list(WPF_VERBS)
    if 'mscoree.dll' not in {name.lower() for name in imports}:
        return []
    sidecar = exe.with_name(exe.name + '.config')
    if not sidecar.is_file() or sidecar.is_symlink():
        return []
    try:
        with sidecar.open('rb') as stream:
            data = stream.read(65536)
    except OSError:
        return []
    text = data.replace(b'\0', b'').decode('utf-8', 'ignore')
    if re.search(r"""\bsku\s*=\s*["']\s*\.NETFramework\s*,\s*Version\s*=\s*v4\.8\s*["']""", text, re.I):
        return ['dotnet48']
    return []


def private_desktop(prefix):
    # Wine updates may recreate desktop links during installer preparation.
    users = prefix / 'drive_c/users'
    for parent in (prefix / 'drive_c', users):
        if parent.is_symlink() or not parent.is_dir():
            return
    for user in users.iterdir():
        if user.is_symlink() or not user.is_dir():
            continue
        path = user / 'Desktop'
        if path.is_symlink():
            link = path.readlink()
            path.unlink()
            try:
                path.mkdir()
            except OSError:
                path.symlink_to(link)
                raise


def configure_wpf(cfg, env, log):
    """Apply settings only to the selected prefix, after the caller takes a snapshot."""
    for key, name, kind, value in (
        (r'HKCU\Software\Wine\X11 Driver', 'UseXVidMode', 'REG_SZ', 'N'),
        (r'HKCU\Software\Microsoft\Avalon.Graphics', 'DisableHWAcceleration', 'REG_DWORD', '1'),
        (r'HKLM\Software\Microsoft\Windows NT\CurrentVersion\FontSubstitutes', 'Segoe UI', 'REG_SZ', 'Arial'),
    ):
        subprocess.run([cfg['runner'], 'reg', 'add', key, '/v', name, '/t', kind,
                        '/d', value, '/f'], env=env, stdout=log, stderr=subprocess.STDOUT,
                       check=True, timeout=90)


def runtime_hints(lines, requested):
    text = '\n'.join(lines)
    issues, actions = [], []
    if 'XF86VidModeSetGamma' in text:
        issues.append('Ошибка гаммы X11. В компонентах выберите настройку WPF для RDP.')
        actions.append('wpf_desktop')
    if any(key in text for key in ('FontFamily.get_FirstFontFamily', 'TypefaceMap.MapUnresolvedCharacters')):
        issues.append('Сбой шрифтов WPF. Установите Arial, Times New Roman и настройки WPF.')
        actions.extend(['arial', 'times', 'wpf_desktop'])
    if 'Wine Mono is not installed' in text or 'CLRRuntimeInfo_GetRuntimeHost' in text:
        issues.append('Wine не смог загрузить среду .NET. Проверьте версию в EXE.config.')
        if 'dotnet48' in requested:
            actions.append('dotnet48')
    return issues, list(dict.fromkeys(actions))
