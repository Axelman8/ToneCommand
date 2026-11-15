"""Native Windows tests of our OWN fake processes, no Codex account/model/device."""
import ctypes
import json
import os
from pathlib import Path
import sys
import threading

import pytest
from fm9 import codex_owned_process as process,codex_boundary as boundary

pytestmark=pytest.mark.skipif(os.name!='nt' or ctypes.sizeof(ctypes.c_void_p)!=8,
    reason='Native Windows x64 candidate job boundary')
PYTHON=str(Path(sys._base_executable).resolve())


def run(tmp_path,code,**kw):
    return process.run([PYTHON,'-c',code],directory=tmp_path,
        env=boundary.environment(os.environ),**kw)


def test_pipe_io_handles_unicode_large_stdin_not_command_line(tmp_path):
    payload=('guitar \u266b '*15000).encode()
    result=run(tmp_path,'import sys; b=sys.stdin.buffer.read(); print(len(b))',stdin=payload)
    assert result.reason=='exit' and result.returncode==0
    assert int(result.stdout.strip())==len(payload)


@pytest.mark.parametrize('breakaway',[False,True])
def test_descendant_program_is_denied_before_its_sentinel_runs(tmp_path,breakaway):
    sentinel=tmp_path/'child-must-not-run.txt'
    child=f'from pathlib import Path; Path({str(sentinel)!r}).write_text("BAD")'
    code=('import subprocess,sys\ntry:\n'
          f' p=subprocess.Popen([sys.executable,"-c",{child!r}],creationflags={0x01000000 if breakaway else 0})\n'
          ' p.wait(); print("CHILD STARTED")\nexcept OSError:\n print("CHILD DENIED")')
    result=run(tmp_path,code,timeout=5.)
    assert result.reason=='exit' and result.returncode==0 and b'CHILD DENIED' in result.stdout
    assert not sentinel.exists()


@pytest.mark.parametrize('mode',['timeout','cancelled','stdout','stderr','combined'])
def test_cancel_timeout_and_combined_output_are_bounded(tmp_path,mode):
    cancel=threading.Event();timer=None
    code='import time; time.sleep(60)'
    if mode=='cancelled':timer=threading.Timer(.25,cancel.set);timer.start()
    if mode in ('stdout','stderr'):
        code=f'import sys,time; sys.{mode}.buffer.write(b"x"*200000);sys.{mode}.flush();time.sleep(60)'
    if mode=='combined':
        code='import sys,time;sys.stdout.buffer.write(b"a"*5000);sys.stdout.flush();sys.stderr.buffer.write(b"b"*5000);sys.stderr.flush();time.sleep(60)'
    try:result=run(tmp_path,code,timeout=.8,cap=8192,cancel=cancel)
    finally:
        if timer:timer.cancel();timer.join()
    assert result.reason==('output_limit' if mode in ('stdout','stderr','combined') else mode)
    assert len(result.stdout)+len(result.stderr)<=8192


def test_precancelled_job_does_not_create_any_process(tmp_path,monkeypatch):
    event=threading.Event();event.set()
    monkeypatch.setattr(process,'_kernel',lambda:pytest.fail('No native setup before pre-cancel'))
    result=run(tmp_path,'raise Exception()',cancel=event)
    assert result.pid is None and result.reason=='cancelled'


def test_cancel_observed_at_successful_exit_still_refuses_result(tmp_path,monkeypatch):
    real_kernel=process._kernel;event=threading.Event()

    def wrapped_kernel():
        kernel=real_kernel();wait=kernel.WaitForSingleObject
        def wait_then_cancel(handle,delay):
            status=wait(handle,delay)
            if delay==25 and status==0:event.set()
            return status
        kernel.WaitForSingleObject=wait_then_cancel
        return kernel

    monkeypatch.setattr(process,'_kernel',wrapped_kernel)
    result=run(tmp_path,'print("completed text")',cancel=event)
    assert result.returncode==0 and result.reason=='cancelled'


@pytest.mark.parametrize('timeout,cap',[(True,1),(-1,1),(float('nan'),1),(601,1),(1,True),(1,0),(1,boundary.MAX_OUTPUT+1)])
def test_bad_bounds_never_start_a_process(tmp_path,timeout,cap,monkeypatch):
    monkeypatch.setattr(process,'_kernel',lambda:pytest.fail('No native setup for invalid bounds'))
    with pytest.raises(boundary.BoundaryError):run(tmp_path,'pass',timeout=timeout,cap=cap)


def test_an_unrelated_inheritable_file_handle_is_not_copied(tmp_path):
    # Synthetic marker only, not any real user secret/TC handle.
    marker=b'test-only-inheritable-private-handle'
    fixture=tmp_path/'marker.bin';fixture.write_bytes(marker)
    import msvcrt
    with fixture.open(mode='rb',buffering=0) as file:
        handle=msvcrt.get_osfhandle(file.fileno());os.set_handle_inheritable(handle,True)
        code=('import ctypes as C,json\nfrom ctypes import wintypes as W\n'
              'k=C.WinDLL("kernel32",use_last_error=True);k.ReadFile.argtypes=[W.HANDLE,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p]\n'
              f'b=C.create_string_buffer({len(marker)});n=W.DWORD();ok=k.ReadFile({handle},b,len(b),C.byref(n),None)\n'
              f'print(json.dumps(dict(inherited=bool(ok and b.raw[:n.value]=={marker!r}))))')
        result=run(tmp_path,code,timeout=3.)
    assert result.reason=='exit' and result.returncode==0
    assert json.loads(result.stdout)['inherited'] is False
