import os,shutil,struct
from pathlib import Path
def machine(exe):
    try:
        with exe.open("rb") as f:
            if f.read(2)!=b"MZ":return ""
            f.seek(60);offset=int.from_bytes(f.read(4),"little")
            f.seek(offset)
            if f.read(4)!=b"PE\0\0":return ""
            return {0x14c:"x86",0x8664:"x64",0xaa64:"ARM64"}.get(int.from_bytes(f.read(2),"little"),"unknown")
    except (OSError,ValueError):return ""
def graphics_plan(c,exe,metadata,gpu,issues,changes):
    arch=machine(exe)
    metadata["Архитектура PE"]=arch
    imports={i.lower() for i in metadata.get("DLL",[])}
    shaders=imports & {"d3d9.dll","d3d11.dll","d3d12.dll","dxgi.dll"}
    metadata["Графические импорты"]=sorted(shaders)
    if not shaders:return
    vulkan=gpu["Vulkan"]
    if vulkan["код"] or not any(t in vulkan["сведения"] for t in ("DISCRETE_GPU","INTEGRATED_GPU")):
        issues.append("Аппаратный Vulkan в этом сеансе не подтверждён. Проверьте драйвер в сеансе запуска игры.")
        return
    if c.get("proton"):return
    dlls=[];env=dict(c.get("env",{}))
    if "WINEDLLOVERRIDES" in env:return
    candidates=set(shaders)
    if "d3d11.dll" in candidates:candidates.add("dxgi.dll")
    if "d3d12.dll" in candidates:candidates.add("d3d12core.dll")
    for lib in sorted(candidates):
        path=exe.parent/lib
        if not path.is_file() or machine(path)!=arch or path.stat().st_size>64*1024**2:continue
        markers=(b"vkd3d",) if lib.startswith("d3d12") else (b"dxvk",)
        data=path.read_bytes().lower()
        if any(m in data for m in markers):dlls.append(lib[:-4])
    if len(dlls)==len(candidates):
        env["WINEDLLOVERRIDES"]=",".join(dlls)+"=n,b";changes["env"]=env
        issues.append("Найдены локальные графические DLL нужной архитектуры. Предлагается включить их для этой игры.")
    elif "d3d12.dll" in shaders and shutil.which("umu-run"):
        roots=[Path.home()/".local/share/Steam",Path.home()/"snap/steam/common/.local/share/Steam"]
        choices=sorted(p for r in roots for pattern in ("steamapps/common/Proton*","compatibilitytools.d/GE-Proton*") for p in r.glob(pattern) if (p/"proton").is_file())
        if choices:
            issues.append("Обнаружен Direct3D 12. Можно попробовать локальный Proton с VKD3D-Proton через UMU при наличии установленного runtime.")
            changes["proton"]=str(choices[-1])
