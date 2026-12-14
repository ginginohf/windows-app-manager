import json
import re


_SCHEMA_VERSION = 1
_MAX_BYTES = 65536
_ID_FIELDS = {'name', 'developer', 'version', 'arch', 'sha256'}
_ARCHITECTURES = {'x86', 'x64', 'arm64'}
_GRAPHICS = {'auto', 'dxvk', 'wined3d', 'vkd3d'}
_DEPENDENCIES = {'vcrun2022', 'd3dx9_43', 'directplay'}


def _check_identity(identity):
    if type(identity) is not dict or identity.keys() != _ID_FIELDS:
        raise ValueError('Invalid identity fields')
    for field in _ID_FIELDS:
        value = identity[field]
        if (type(value) is not str or not value.strip() or len(value) > 256
                or not value.isprintable()):
            raise ValueError(f'Invalid identity field: {field}')
    if identity['arch'] not in _ARCHITECTURES:
        raise ValueError('Unsupported architecture')
    if not re.fullmatch(r'[0-9a-fA-F]{64}', identity['sha256']):
        raise ValueError('Invalid SHA256 digest')


def _check_profile(profile):
    if type(profile) is not dict or profile.keys() != {'schema_version', 'identity', 'settings'}:
        raise ValueError('Invalid profile fields')
    version = profile['schema_version']
    if type(version) is not int or version != _SCHEMA_VERSION:
        raise ValueError('Unsupported schema version')
    _check_identity(profile['identity'])
    settings = profile['settings']
    if type(settings) is not dict or settings.keys() - {'graphics', 'dependencies'}:
        raise ValueError('Invalid settings')
    if 'graphics' in settings:
        graphics = settings['graphics']
        if type(graphics) is not str or graphics not in _GRAPHICS:
            raise ValueError('Unsupported graphics setting')
    if 'dependencies' in settings:
        deps = settings['dependencies']
        if type(deps) is not list or len(deps) > len(_DEPENDENCIES):
            raise ValueError('Invalid dependencies list')
        if any(type(dep) is not str or dep not in _DEPENDENCIES for dep in deps):
            raise ValueError('Unsupported dependency')
        if len(set(deps)) != len(deps):
            raise ValueError('Duplicate dependency')


def _check_size(text):
    if type(text) is not str or len(text) > _MAX_BYTES or len(text.encode('utf-8')) > _MAX_BYTES:
        raise ValueError('Invalid profile text or size')


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'Duplicate field: {key}')
        obj[key] = value
    return obj


def encode_profile(identity, settings):
    profile = {'schema_version': _SCHEMA_VERSION, 'identity': identity, 'settings': settings}
    _check_profile(profile)
    text = json.dumps(profile, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    _check_size(text)
    return text


def decode_profile(text):
    _check_size(text)
    try:
        profile = json.loads(text, object_pairs_hook=_unique_object)
    except RecursionError as exc:
        raise ValueError('Profile nesting is too deep') from exc
    _check_profile(profile)
    return profile


def match_profile(profile, identity):
    _check_profile(profile)
    _check_identity(identity)
    saved = profile['identity']
    if saved['sha256'].lower() == identity['sha256'].lower():
        return 'exact'
    if all(saved[field] == identity[field] for field in ('name', 'developer', 'arch')):
        return 'suggested'
    return 'none'
