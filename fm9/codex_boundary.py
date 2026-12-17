"""Text-planning command and output contract, without performing any IO.

An output schema is not a sandbox. A runner must separately establish its
capability boundary. The qualified runner owns execution and account access.
"""
from dataclasses import dataclass
import json
import math
from pathlib import Path

RELEASED = True
DISABLED_HOST_NOTICE = (
    'Code Mode is unavailable because code-mode host is disabled. Code mode will '
    'fail closed; enable `features.code_mode_host` and install `codex-code-mode-host`.')
MAX_INPUT = 2 * 1024 * 1024
MAX_OUTPUT = 1024 * 1024
MAX_EVENTS = 4096
DISABLED = (
    'shell_tool', 'unified_exec', 'apps', 'plugins', 'remote_plugin', 'hooks',
    'browser_use', 'browser_use_external', 'computer_use', 'image_generation',
    'view_image', 'multi_agent', 'sleep_tool', 'goals', 'skill_search',
    'skill_mcp_dependency_install', 'workspace_dependencies', 'code_mode',
    'code_mode_host', 'js_repl', 'memories', 'enable_request_compression',
    'daemon_auto_start', 'shell_snapshot',
)
ENV_KEYS = frozenset(('PATH', 'SYSTEMROOT', 'COMSPEC', 'TEMP', 'TMP',
                      'USERPROFILE', 'APPDATA', 'LOCALAPPDATA'))


class BoundaryError(ValueError):
    """A bounded, non-reflective failure safe to report to the application."""


def environment(source):
    """No provider credentials, shell configuration or home overrides."""
    return {key: value for key, value in source.items() if key.upper() in ENV_KEYS}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BoundaryError('Duplicate JSON key')
        result[key] = value
    return result


def _constant(_):
    raise BoundaryError('Non-finite JSON number')


def strict_json(text):
    try:
        return json.loads(text, object_pairs_hook=_unique, parse_constant=_constant)
    except (ValueError, TypeError, RecursionError) as error:
        raise BoundaryError('Invalid strict JSON') from error


def command(binary, directory, schema, model):
    """A fixed candidate profile, not permission to execute or a safe-run claim.

    The caller owns directory/schema; prompt data goes on stdin, never argv.
    Existing Codex-managed authentication is not copied or relocated.
    """
    binary, directory, schema = Path(binary), Path(directory), Path(schema)
    if (not binary.is_absolute() or binary.suffix.lower() != '.exe'
            or not directory.is_absolute() or not schema.is_absolute()
            or schema.parent != directory or schema.suffix != '.json'):
        raise BoundaryError('Explicit native executable and owned schema paths required')
    if (type(model) is not str or not 1 <= len(model) <= 128 or model.startswith('-')
            or any(not (ch.isascii() and (ch.isalnum() or ch in '-_./:')) for ch in model)):
        raise BoundaryError('Explicit bounded model identifier required')
    args = [str(binary), 'exec', '--ignore-user-config', '--ephemeral',
            '--skip-git-repo-check', '--sandbox', 'read-only', '--color', 'never',
            '--model', model, '--json', '--output-schema', str(schema),
            '-c', 'web_search="disabled"', '-c', 'project_doc_max_bytes=0',
            '-c', 'approval_policy="never"', '-c', 'allow_login_shell=false']
    for name in DISABLED:
        args.extend(('--disable', name))
    args.append('-')
    return args


@dataclass(frozen=True)
class Result:
    pid: int | None
    reason: str
    returncode: int | None
    stdout: bytes
    stderr: bytes


def _finite(value, depth=0):
    if depth > 64:
        raise BoundaryError('JSON nesting limit')
    if isinstance(value, float) and not math.isfinite(value):
        raise BoundaryError('Non-finite JSON number')
    if isinstance(value, dict):
        for child in value.values():
            _finite(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            _finite(child, depth + 1)


def decode(result, validate, *, record_notice=None):
    """Accept one complete text-only turn, then require the host's validator.

    Reject all tool items, including questions. TC's structured clarification
    is data validated by the host, not an independently executed CLI tool.
    This is output admission, NOT prevention of a side effect before output.
    """
    if not callable(validate):
        raise BoundaryError('Host semantic validator required')
    if result.reason != 'exit' or result.returncode != 0:
        raise BoundaryError('Planner process did not complete successfully')
    if type(result.stdout) is not bytes or not 0 < len(result.stdout) <= MAX_OUTPUT:
        raise BoundaryError('Planner output size limit')
    try:
        text = result.stdout.decode('utf-8', errors='strict')
    except UnicodeError as error:
        raise BoundaryError('Planner output is not UTF-8') from error
    lines = text.splitlines()
    if not lines or len(lines) > MAX_EVENTS or any(not line.strip() for line in lines):
        raise BoundaryError('Planner event count or empty event')
    phase = 0
    messages = []
    notice_seen = False
    for line in lines:
        event = strict_json(line)
        if type(event) is not dict:
            raise BoundaryError('Planner event must be an object')
        kind = event.get('type')
        if kind == 'thread.started' and phase == 0:
            phase = 1
        elif kind == 'item.completed' and phase == 1 and not notice_seen:
            # The SDK distinguishes a non-fatal ErrorItem from fatal stream
            # events. CLI0.178 also emits its optional severity="warning".
            # Admit only the measured warning shape and this exact
            # measured pre-turn capability-disabled notice, never any generic
            # startup error, and require the caller to retain it explicitly.
            item = event.get('item')
            if (set(event) != {'type', 'item'} or type(item) is not dict
                    or set(item) not in ({'id', 'type', 'message'}, {'id', 'type', 'message', 'severity'})
                    or ('severity' in item and item['severity'] != 'warning') or item['type'] != 'error'
                    or type(item['id']) is not str or not 1 <= len(item['id']) <= 128
                    or item['message'] != DISABLED_HOST_NOTICE or not callable(record_notice)):
                raise BoundaryError('Unrecognized or unrecorded pre-turn diagnostic')
            record_notice(dict(kind='code_mode_disabled', message=DISABLED_HOST_NOTICE))
            notice_seen = True
        elif kind == 'turn.started' and phase == 1:
            phase = 2
        elif kind in ('item.started', 'item.updated', 'item.completed') and phase == 2:
            item = event.get('item')
            if type(item) is not dict or item.get('type') not in ('agent_message', 'reasoning'):
                raise BoundaryError('Unexpected or tool-bearing planner item')
            if item['type'] == 'agent_message' and kind == 'item.completed':
                if type(item.get('text')) is not str:
                    raise BoundaryError('Planner message must be text')
                messages.append(item['text'])
        elif kind == 'turn.completed' and phase == 2:
            phase = 3
        else:
            raise BoundaryError('Unexpected or incomplete planner event')
    if phase != 3 or len(messages) != 1:
        raise BoundaryError('Exactly one complete planner answer required')
    raw = strict_json(messages[0])
    if type(raw) is not dict:
        raise BoundaryError('Planner answer must be an object')
    _finite(raw)
    try:
        validated = validate(raw)
    except BoundaryError:
        raise  # Already bounded host diagnostic, not raw model text.
    except (ValueError, TypeError, KeyError) as error:
        raise BoundaryError('Host rejected the planner answer') from error
    if type(validated) is not dict:
        raise BoundaryError('Host validator must return a validated object')
    return validated
