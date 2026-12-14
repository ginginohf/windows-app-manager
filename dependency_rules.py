import re


_DLL_VERBS = {
    'vcruntime140.dll': 'vcrun2022',
    'msvcp140.dll': 'vcrun2022',
    'd3dx9_43.dll': 'd3dx9_43',
    'dplayx.dll': 'directplay',
}
_MISSING_IMPORT = re.compile(
    r'(?:[0-9a-f]+:)*err:module:import_dll\s+Library\s+'
    r'(?P<dll>[\w.-]+\.dll)(?:\s+\(which is needed by .+\))?\s+not found\.?',
    re.ASCII | re.IGNORECASE,
)


def recommendations(imports, log):
    """Return sorted (winetricks verb, evidence level) pairs."""
    levels = {}
    if isinstance(imports, str):
        imports = (imports,)
    for name in imports or ():
        if isinstance(name, str):
            verb = _DLL_VERBS.get(name.lower())
            if verb:
                levels[verb] = 'possible'

    lines = log.splitlines() if isinstance(log, str) else log
    for line in lines or ():
        if isinstance(line, str):
            match = _MISSING_IMPORT.fullmatch(line.strip())
            if match:
                verb = _DLL_VERBS.get(match['dll'].lower())
                if verb:
                    levels[verb] = 'confirmed'
    return sorted(levels.items())
