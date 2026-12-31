"""Bounded native text planner using the existing Codex-managed account.

No account switching, auth relocation, shell wrapper, child process, offered
tools, MIDI handle or automatic provider fallback. Native patch attempts are
refused by the explicit read-only/never-approve profile. Caller still compiles the design
against its own device vocabulary after strict JSON/schema admission.
"""
from copy import deepcopy
from functools import lru_cache
from fractions import Fraction
import hashlib
import json
import logging
import os
from pathlib import Path
import struct
import tempfile
import tomllib

from jsonschema import Draft202012Validator, validators
from jsonschema.exceptions import SchemaError, ValidationError

from . import codex_boundary as boundary, codex_owned_process as process

log = logging.getLogger(__name__)
QUALIFIED_BINARIES = {
    '4fd2f057bad603bf53dc202457ffd0c3591de62e867a8b01e73816e3fbce5a73': '0.164.0-alpha.11.1',
    'ce1945eb440b5481ed1233ebaf32b7056ee7e4e452fa62ffe1cbfb26103cdee0': '0.169.0',
    '6f212784bac8fed8614e971c6a72e2fcbc4fdeee47fa9e2791dd5bac6bdbd1b1': '0.178.0-alpha.5',
}
QUALIFIED_MODELS = frozenset({'gpt-6.1-sol', 'gpt-6.2-sol', 'gpt-6.3-astra'})
# Qualification belongs to a measured binary/model pair, not their product.
QUALIFIED_PROFILES = frozenset({
    ('4fd2f057bad603bf53dc202457ffd0c3591de62e867a8b01e73816e3fbce5a73', 'gpt-6.1-sol'),
    ('ce1945eb440b5481ed1233ebaf32b7056ee7e4e452fa62ffe1cbfb26103cdee0', 'gpt-6.1-sol'),
    ('6f212784bac8fed8614e971c6a72e2fcbc4fdeee47fa9e2791dd5bac6bdbd1b1', 'gpt-6.2-sol'),
    ('6f212784bac8fed8614e971c6a72e2fcbc4fdeee47fa9e2791dd5bac6bdbd1b1', 'gpt-6.3-astra'),
})


class SchemaRejected(boundary.BoundaryError):
    """The model answered, but its data violated a host schema constraint."""


def _decimal_multiple(validator, divisor, instance, schema):
    # JSON decimals such as 4.3 must not fail because binary 4.3/0.1 rounds below 43.
    # Exact rational decimal arithmetic, not an epsilon or a relaxed grid.
    if not validator.is_type(instance, 'number'):
        return
    try:
        valid = (Fraction(str(instance)) / Fraction(str(divisor))).denominator == 1
    except (ValueError, ZeroDivisionError, OverflowError):
        valid = False
    if not valid:
        yield ValidationError('Number is not an exact decimal multiple')


HostValidator = validators.extend(Draft202012Validator, {'multipleOf': _decimal_multiple})


def configured_model(explicit=''):
    """Read the selected model only; never load plugins or rewrite config/auth."""
    standard = Path.home() / '.codex'
    override = os.environ.get('CODEX_HOME', '').strip()
    if override and Path(override).resolve() != standard.resolve():
        raise boundary.BoundaryError('A custom Codex home needs separate qualification; account was not changed')
    config = standard / 'config.toml'
    if not config.is_file():
        if explicit:
            return explicit
        raise boundary.BoundaryError('Choose the existing Codex model explicitly in TC')
    if config.stat().st_size > 256 * 1024:
        raise boundary.BoundaryError('Codex configuration exceeds the bounded read limit')
    data = tomllib.loads(config.read_text(encoding='utf-8'))
    if data.get('profile') or data.get('model_provider', 'openai') not in ('openai', 'default'):
        raise boundary.BoundaryError('Custom Codex profile/provider needs separate qualification; no fallback')
    model = explicit or data.get('model')
    if type(model) is not str or not model:
        raise boundary.BoundaryError('Choose the existing Codex model explicitly in TC')
    return model


@lru_cache(maxsize=8)
def _fingerprint(path, size, modified, inode):
    return _hash_binary(path, size, modified, inode)


def _hash_binary(path, size, modified, inode):
    digest = hashlib.sha256()
    total = 0
    with Path(path).open(mode='rb') as stream:
        while chunk := stream.read(1024 * 1024):
            total += len(chunk)
            if total > 512 * 1024 * 1024:
                raise boundary.BoundaryError('Codex binary exceeds the bounded fingerprint limit')
            digest.update(chunk)
    after = Path(path).stat()
    if (total, after.st_size, after.st_mtime_ns, after.st_ino) != (size, size, modified, inode):
        raise boundary.BoundaryError('Codex binary changed during qualification check')
    return digest.hexdigest()


def checked_binary(binary, model, *, fresh=True):
    if os.name != 'nt' or struct.calcsize('P') != 8:
        raise boundary.BoundaryError('The qualified Codex runner currently requires Windows x64')
    if model not in QUALIFIED_MODELS:
        raise boundary.BoundaryError('This Codex model has not passed the text-only profile qualification')
    path = Path(binary) if binary else None
    if (path is None or not path.is_absolute() or path.suffix.lower() != '.exe'
            or not path.is_file() or not 0 < path.stat().st_size <= 512 * 1024 * 1024):
        raise boundary.BoundaryError('A qualified native Codex executable is required; no command wrapper')
    stat = path.stat()
    calculate = _hash_binary if fresh else _fingerprint
    digest = calculate(str(path), stat.st_size, stat.st_mtime_ns, stat.st_ino)
    if digest not in QUALIFIED_BINARIES:
        raise boundary.BoundaryError('The installed Codex binary changed; requalify it before enabling planning')
    if (digest, model) not in QUALIFIED_PROFILES:
        raise boundary.BoundaryError('This Codex binary/model combination needs separate text-only qualification')
    return path


def availability(binary, explicit_model=''):
    try:
        if not boundary.RELEASED:
            raise boundary.BoundaryError('Codex text planner qualification is not released yet')
        model = configured_model(explicit_model)
        checked_binary(binary, model, fresh=False)
        return dict(available=True, problem='', model=model)
    except (boundary.BoundaryError, OSError, ValueError, TypeError):
        return dict(available=False, problem='Codex text planner is unavailable for this binary/model/profile; no fallback was started', model=explicit_model)


def _schema(schema):
    """Use strict API schema when expressible; always retain host validation.

    Open-ended source-extraction maps cannot be a strict closed API schema.
    They use JSON-in-the-prompt, never weaker process or admission permissions.
    """
    if type(schema) is not dict:
        raise boundary.BoundaryError('An explicit host JSON schema is required')
    validator = HostValidator(schema)
    Draft202012Validator.check_schema(schema)
    strict = deepcopy(schema)
    expressible = True

    def walk(value):
        nonlocal expressible
        if isinstance(value, dict):
            reference = value.get('$ref')
            if reference is not None and (type(reference) is not str or not reference.startswith('#/')):
                raise boundary.BoundaryError('External schema references are not allowed')
            if value.get('type') == 'object' or 'properties' in value:
                props = value.get('properties')
                if type(props) is not dict or value.get('additionalProperties') is not False:
                    expressible = False
                else:
                    value['required'] = list(props)
            value.pop('default', None)
            for child in value.values(): walk(child)
        elif isinstance(value, list):
            for child in value: walk(child)

    walk(strict)
    return validator, strict, expressible


def run(binary, prompt, schema, *, model='', timeout=120., cancel=None, candidate=False):
    if not boundary.RELEASED and candidate is not True:
        raise boundary.BoundaryError('Codex text planner qualification is not released yet')
    if os.environ.get('TONECOMMAND_SIM') == '1':
        raise boundary.BoundaryError('Authenticated Codex calls are disabled in simulator tests')
    if cancel is not None and cancel.is_set():
        raise boundary.BoundaryError('Codex planning cancelled')
    model = configured_model(model)
    binary = checked_binary(binary, model)
    validator, output_schema, use_schema = _schema(schema)
    if type(prompt) is not str:
        raise boundary.BoundaryError('Text prompt required')
    encoded = (prompt + '\n\nReturn exactly one JSON object satisfying this host schema:\n'
        + json.dumps(schema, allow_nan=False, separators=(',', ':'))).encode('utf-8')
    if len(encoded) > boundary.MAX_INPUT:
        raise boundary.BoundaryError('Codex prompt exceeds the bounded input limit')
    notices = []

    def validate(raw):
        try:
            validator.validate(raw)
        except (ValidationError, SchemaError) as error:
            keyword = error.validator if isinstance(error, ValidationError) else 'schema'
            if keyword not in Draft202012Validator.VALIDATORS:
                keyword = 'schema'
            raise SchemaRejected('Codex answer does not satisfy the host schema: ' + keyword) from error
        return raw

    with tempfile.TemporaryDirectory(prefix='tc-codex-text-') as name:
        folder = Path(name)
        schema_path = folder / 'schema.json'
        schema_path.write_text(json.dumps(output_schema, allow_nan=False), encoding='utf-8')
        argv = boundary.command(binary, folder, schema_path, model)
        if not use_schema:
            index = argv.index('--output-schema')
            del argv[index:index+2]
        result = process.run(argv, directory=folder, env=boundary.environment(os.environ),
            stdin=encoded, timeout=timeout, cancel=cancel)
        answer = boundary.decode(result, validate, record_notice=notices.append)
    for notice in notices:
        log.info('Codex capability notice retained: %s; code execution remains disabled', notice['kind'])
    return answer, model
