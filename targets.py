"""Discover targets without running Wine or following links outside the prefix."""
import re
from pathlib import Path


def drive(cfg):
    prefix = Path(cfg["prefix"])
    direct = prefix / "drive_c"
    return direct if direct.is_dir() else prefix / "pfx/drive_c"


def registered(root):
    """DisplayIcon is a ranking hint, never a command to execute."""
    found = set()
    for name in ("system.reg", "user.reg"):
        try:
            with (root.parent / name).open(errors="replace") as reg:
                for line in reg:
                    if line.startswith('"DisplayIcon"='):
                        match = re.search(r'(?i)c:[\\/]+([^"]+?\.exe)', line)
                        if match:
                            found.add(re.sub(r'[\\/]+', '/', match[1]).casefold())
        except OSError:
            pass
    return found


def candidates(cfg, misa_setup):
    root = drive(cfg)
    if not root.is_dir():
        return []
    base = root.resolve()
    icons = registered(root)
    source = Path(cfg.get("exe", "")).resolve()
    name = re.sub(r'[^\w]', '', cfg["name"].casefold())
    results = []
    for path in root.rglob("*"):
        if path.suffix.casefold() != ".exe":
            continue
        rel = path.relative_to(root)
        parts = [s.casefold() for s in rel.parts]
        stem = path.stem.casefold()
        if parts[0] == "windows" or set(parts[:-1]).intersection({
            "temp", "tmp", "windows nt", "common files", "windows media player",
            "internet explorer", "anticheatexpert", "_commonredist", "installer",
            "easyanticheat", "microsoft.net", "redist", "crashreporter"
        }):
            continue
        if re.search(r'^(unins|setup|install|vc[_-]?redist|vcredist|dxsetup|7z$|update[r]?$|crash|epicwebhelper|unitycrash)|anticheat|(?:setup|uninstall|updater)$', stem):
            continue
        try:
            target = path.resolve(strict=True)
            if not target.is_relative_to(base) or target == source or not target.is_file():
                continue
            modified = path.stat().st_mtime
        except (OSError, RuntimeError):
            continue
        misa = cfg.get("sha256") == misa_setup and parts[-2:] == ["misadesktop", "misa.exe"]
        product = re.sub(r'[^\w]', '', path.parent.name.casefold())
        helper = any(x in stem for x in ("helper", "monitor", "reporter", "service"))
        results.append((misa, not helper, '/'.join(parts) in icons,
                        len(product) >= 4 and product in name, stem == "launcher",
                        stem == cfg["name"].casefold(), -len(parts), modified, str(path)))
    return [entry[-1] for entry in sorted(results, reverse=True)]
