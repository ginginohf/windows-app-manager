from pathlib import Path
import os,shutil

def wrap(folder,config,command):
    if not shutil.which("bwrap"):raise ValueError("Не установлен bubblewrap")
    prefix=Path(config["prefix"])
    if prefix!=folder/"prefix" or prefix.is_symlink():raise ValueError("Для изоляции нужен собственный префикс")
    if config.get("proton"):raise ValueError("Изоляция поддерживается для Wine")
    home=Path.home()
    game=Path(config["exe"]).parent.resolve()
    if game in (home,Path("/")):raise ValueError("Переместите программу в отдельную папку")
    args=["bwrap","--die-with-parent","--new-session","--unshare-pid","--unshare-ipc",
          "--ro-bind","/usr","/usr","--ro-bind","/etc","/etc","--dev-bind","/dev","/dev",
          "--proc","/proc","--tmpfs","/tmp","--tmpfs",str(home),"--ro-bind-try","/tmp/.X11-unix","/tmp/.X11-unix",
          "--unsetenv","DBUS_SESSION_BUS_ADDRESS","--unsetenv","SSH_AUTH_SOCK"]
    for part in ("bin","sbin","lib","lib64"):
        if Path("/"+part).exists():args+=["--symlink","usr/"+part,"/"+part]
    if not config.get("network"):args+=["--unshare-net"]
    else:
        # /etc is visible, but Ubuntu points resolv.conf at a file under /run.
        resolver = Path("/etc/resolv.conf")
        if resolver.is_symlink():
            target = resolver.resolve()
            if target in (Path("/run/systemd/resolve/stub-resolv.conf"),
                          Path("/run/systemd/resolve/resolv.conf"),
                          Path("/run/NetworkManager/resolv.conf")) and target.is_file():
                args += ["--ro-bind", str(target), str(target)]
    if config.get("share_home"):args+=["--bind",str(home),str(home)]
    args+=["--ro-bind",str(game),str(game),"--bind",str(folder),str(folder)]
    for line in config.get("folders","").splitlines():
        p=Path(line).resolve(strict=True)
        if p in (home,Path("/")) or not p.is_dir():raise ValueError(str(p))
        args+=["--bind",str(p),str(p)]
    return args+["--chdir",str(game),"--",*command]


def launch_command(folder, config, command):
    """Select the launching session's Xauthority at run time, including KDE XWayland."""
    import shlex
    argv = wrap(folder, config, command)
    # Insert positional arguments before --chdir, never interpolate app paths into shell code.
    split = len(argv) - len(command) - 3
    assert argv[split] == '--chdir'
    prelude = '''set --
auth=${XAUTHORITY:-"$HOME/.Xauthority"}
case "$auth" in
    "$HOME/.Xauthority"|"/run/user/$(id -u)"/xauth_*)
        if [ -f "$auth" ] && [ ! -L "$auth" ] && [ "$(stat -c %u -- "$auth")" = "$(id -u)" ] && [ "$(realpath -- "$auth")" = "$auth" ]; then
            set -- --ro-bind "$auth" /tmp/.wam-xauthority --setenv XAUTHORITY /tmp/.wam-xauthority
        fi
        ;;
esac
'''
    return prelude, shlex.join(argv[:split]) + ' "$@" ' + shlex.join(argv[split:])
