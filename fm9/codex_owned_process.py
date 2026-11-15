"""Windows-only candidate process boundary, no TC/MIDI/account integration.

Create suspended, inherit ONLY three pipe handles, assign our one-process job
before resume. No child programs; timeout/cancellation owns only this job.
This is process ownership/isolation, not a general filesystem/network sandbox.
"""
import ctypes as C
from ctypes import wintypes as W
import math
import os
from pathlib import Path
import subprocess
import threading
import time

from .codex_boundary import BoundaryError, MAX_INPUT, MAX_OUTPUT, Result


class _SA(C.Structure):
    _fields_ = [('length', W.DWORD), ('descriptor', C.c_void_p), ('inherit', W.BOOL)]


class _Basic(C.Structure):
    _fields_ = [('process_time', C.c_longlong), ('job_time', C.c_longlong),
                ('flags', W.DWORD), ('min_working', C.c_size_t), ('max_working', C.c_size_t),
                ('active', W.DWORD), ('affinity', C.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD)]


class _IO(C.Structure):
    _fields_ = [(name, C.c_ulonglong) for name in ('read_ops', 'write_ops', 'other_ops', 'read_bytes', 'write_bytes', 'other_bytes')]


class _Limits(C.Structure):
    _fields_ = [('basic', _Basic), ('io', _IO), ('process_memory', C.c_size_t),
                ('job_memory', C.c_size_t), ('peak_process', C.c_size_t), ('peak_job', C.c_size_t)]


class _SI(C.Structure):
    _fields_ = [('cb', W.DWORD), ('reserved', W.LPWSTR), ('desktop', W.LPWSTR), ('title', W.LPWSTR),
                *[(name, W.DWORD) for name in ('x', 'y', 'xsize', 'ysize', 'xchars', 'ychars', 'fill', 'flags')],
                ('show', W.WORD), ('reserved_count', W.WORD), ('reserved_bytes', C.c_void_p),
                ('stdin', W.HANDLE), ('stdout', W.HANDLE), ('stderr', W.HANDLE)]


class _SIX(C.Structure):
    _fields_ = [('si', _SI), ('attributes', C.c_void_p)]


class _PI(C.Structure):
    _fields_ = [('process', W.HANDLE), ('thread', W.HANDLE), ('pid', W.DWORD), ('tid', W.DWORD)]


def _kernel():
    k = C.WinDLL('kernel32', use_last_error=True)
    signatures = {
        'CreateJobObjectW': ([C.c_void_p, W.LPCWSTR], W.HANDLE),
        'SetInformationJobObject': ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD], W.BOOL),
        'CreatePipe': ([C.POINTER(W.HANDLE), C.POINTER(W.HANDLE), C.POINTER(_SA), W.DWORD], W.BOOL),
        'SetHandleInformation': ([W.HANDLE, W.DWORD, W.DWORD], W.BOOL),
        'InitializeProcThreadAttributeList': ([C.c_void_p, W.DWORD, W.DWORD, C.POINTER(C.c_size_t)], W.BOOL),
        'UpdateProcThreadAttribute': ([C.c_void_p, W.DWORD, C.c_size_t, C.c_void_p, C.c_size_t, C.c_void_p, C.c_void_p], W.BOOL),
        'DeleteProcThreadAttributeList': ([C.c_void_p], None),
        'CreateProcessW': ([W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD,
                            C.c_void_p, W.LPCWSTR, C.POINTER(_SIX), C.POINTER(_PI)], W.BOOL),
        'AssignProcessToJobObject': ([W.HANDLE, W.HANDLE], W.BOOL),
        'ResumeThread': ([W.HANDLE], W.DWORD),
        'ReadFile': ([W.HANDLE, C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p], W.BOOL),
        'WriteFile': ([W.HANDLE, C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p], W.BOOL),
        'WaitForSingleObject': ([W.HANDLE, W.DWORD], W.DWORD),
        'GetExitCodeProcess': ([W.HANDLE, C.POINTER(W.DWORD)], W.BOOL),
        'TerminateJobObject': ([W.HANDLE, W.UINT], W.BOOL),
        'TerminateProcess': ([W.HANDLE, W.UINT], W.BOOL),
        'CloseHandle': ([W.HANDLE], W.BOOL),
    }
    for name, (args, result) in signatures.items():
        function = getattr(k, name);function.argtypes = args;function.restype = result
    return k


def run(argv, *, directory, env, stdin=b'', timeout=120., cap=MAX_OUTPUT, cancel=None):
    """No shell interpretation, inherited TC handles, breakaway or retries."""
    if (os.name != 'nt' or C.sizeof(C.c_void_p) != 8 or not argv
            or any(type(arg) is not str or '\0' in arg for arg in argv)
            or not Path(argv[0]).is_absolute() or not Path(directory).is_absolute()):
        raise BoundaryError('Native Windows x64 and explicit argv/directory required')
    if (type(stdin) is not bytes or len(stdin) > MAX_INPUT or type(cap) is not int
            or not 0 < cap <= MAX_OUTPUT or type(timeout) not in (int, float)
            or not math.isfinite(timeout) or not 0 < timeout <= 600
            or type(env) is not dict
            or any(type(key) is not str or type(value) is not str or '\0' in key + value or '=' in key for key, value in env.items())):
        raise BoundaryError('Finite process/input/output/environment bounds required')
    command = subprocess.list2cmdline(argv)
    if len(command.encode('utf-16-le')) // 2 >= 32767:
        raise BoundaryError('Native command line limit')
    if cancel is not None and cancel.is_set():
        return Result(None, 'cancelled', None, b'', b'')
    k = _kernel();owned = set();readers = [];writer = None;attrs = None;attributes_ready = False
    buffers = {'stdout': bytearray(), 'stderr': bytearray()}
    lock = threading.Lock();handle_lock = threading.Lock();overflow = threading.Event();io_error = threading.Event()
    pi = _PI();job = None;assigned = False

    def checked(ok):
        if not ok:raise C.WinError(C.get_last_error())

    def close(handle):
        with handle_lock:
            if handle in owned:
                owned.remove(handle);k.CloseHandle(handle)

    def drain(handle, key):
        try:
            chunk = C.create_string_buffer(4096);count = W.DWORD()
            while True:
                if not k.ReadFile(handle, chunk, len(chunk), C.byref(count), None):
                    if C.get_last_error() not in (6, 109, 232):io_error.set()
                    return
                if not count.value:return
                with lock:
                    remaining = cap - sum(len(value) for value in buffers.values())
                    buffers[key].extend(chunk.raw[:min(remaining, count.value)])
                    if count.value > remaining:overflow.set();return
        finally:close(handle)

    def feed(handle):
        try:
            for offset in range(0, len(stdin), 4096):
                chunk = stdin[offset:offset + 4096];written = W.DWORD()
                if not k.WriteFile(handle, chunk, len(chunk), C.byref(written), None):
                    if C.get_last_error() not in (6, 109, 232):io_error.set()
                    return
                if written.value != len(chunk):io_error.set();return
        finally:close(handle)

    try:
        job = k.CreateJobObjectW(None, None);checked(job);owned.add(job)
        limits = _Limits();limits.basic.flags = 0x2000 | 0x8 | 0x100
        limits.basic.active = 1;limits.process_memory = 512 * 1024 * 1024
        checked(k.SetInformationJobObject(job, 9, C.byref(limits), C.sizeof(limits)))
        sa = _SA(C.sizeof(_SA), None, True)

        def pipe():
            read, write = W.HANDLE(), W.HANDLE()
            checked(k.CreatePipe(C.byref(read), C.byref(write), C.byref(sa), 0))
            owned.update((read.value, write.value));return read.value, write.value

        child_in, parent_in = pipe();parent_out, child_out = pipe();parent_err, child_err = pipe()
        for handle in (parent_in, parent_out, parent_err):checked(k.SetHandleInformation(handle, 1, 0))
        size = C.c_size_t();k.InitializeProcThreadAttributeList(None, 1, 0, C.byref(size))
        if not 0 < size.value < 65536:raise BoundaryError('Invalid native attribute allocation')
        attrs = C.create_string_buffer(size.value)
        checked(k.InitializeProcThreadAttributeList(attrs, 1, 0, C.byref(size)))
        attributes_ready = True
        handles = (W.HANDLE * 3)(child_in, child_out, child_err)
        checked(k.UpdateProcThreadAttribute(attrs, 0, 0x20002, handles, C.sizeof(handles), None, None))
        startup = _SIX();startup.si.cb = C.sizeof(startup);startup.si.flags = 0x100
        startup.si.stdin = child_in;startup.si.stdout = child_out;startup.si.stderr = child_err
        startup.attributes = C.cast(attrs, C.c_void_p)
        block = C.create_unicode_buffer('\0'.join(f'{key}={env[key]}' for key in sorted(env, key=str.upper)) + '\0\0')
        checked(k.CreateProcessW(argv[0], C.create_unicode_buffer(command), None, None, True,
                0x08000000 | 0x00080000 | 0x400 | 0x4, block, str(directory), C.byref(startup), C.byref(pi)))
        owned.update((pi.process, pi.thread))
        checked(k.AssignProcessToJobObject(job, pi.process));assigned = True
        for handle in (child_in, child_out, child_err):close(handle)
        for handle, key in ((parent_out, 'stdout'), (parent_err, 'stderr')):
            thread = threading.Thread(target=drain, args=(handle, key), daemon=True)
            readers.append(thread);thread.start()
        writer = threading.Thread(target=feed, args=(parent_in,), daemon=True);writer.start()
        if k.ResumeThread(pi.thread) == 0xffffffff:raise C.WinError(C.get_last_error())
        started = time.monotonic();reason = 'exit'
        while True:
            status = k.WaitForSingleObject(pi.process, 25)
            if status == 0:break
            if status != 258:raise C.WinError(C.get_last_error())
            if overflow.is_set():reason = 'output_limit';break
            if io_error.is_set():reason = 'stream_error';break
            if cancel is not None and cancel.is_set():reason = 'cancelled';break
            if time.monotonic() - started >= timeout:reason = 'timeout';break
        if reason != 'exit':checked(k.TerminateJobObject(job, 1))
        if k.WaitForSingleObject(pi.process, 3000) != 0:raise BoundaryError('Owned process did not finish')
        code = W.DWORD();checked(k.GetExitCodeProcess(pi.process, C.byref(code)))
        for thread in readers + [writer]:thread.join(3)
        if any(thread.is_alive() for thread in readers + [writer]):raise BoundaryError('Owned pipe did not close')
        if cancel is not None and cancel.is_set():reason = 'cancelled'
        elif overflow.is_set():reason = 'output_limit'
        elif io_error.is_set():reason = 'stream_error'
        return Result(pi.pid, reason, code.value, bytes(buffers['stdout']), bytes(buffers['stderr']))
    finally:
        if pi.process:
            # Handles are ours, created suspended. Never target a caller PID.
            if assigned and job:k.TerminateJobObject(job, 1)
            elif k.WaitForSingleObject(pi.process, 0) == 258:k.TerminateProcess(pi.process, 1)
            k.WaitForSingleObject(pi.process, 3000)
        for thread in readers + ([writer] if writer else []):thread.join(3)
        if attributes_ready:k.DeleteProcThreadAttributeList(attrs)
        for handle in list(owned):close(handle)
