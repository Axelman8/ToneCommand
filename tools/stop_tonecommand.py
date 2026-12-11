"""Close this Windows checkout's verified TC server normally, never force it.

No preset reload, Store, parameter write or unknown-process takeover. The
existing authenticated Disconnect must finish before the console receives
Ctrl+C. Refusal or timeout stops this tool, not another application.
"""
import ctypes
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.request import HTTPRedirectHandler,ProxyHandler,Request,build_opener

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8909'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise RuntimeError('Local TC stop requests must not redirect')


def local(path,body=None,key=None):
    headers={}
    if key is not None:headers['X-ToneCommand-Key']=key
    data=None if body is None else json.dumps(body).encode('utf-8')
    if data is not None:headers['Content-Type']='application/json'
    request=Request(BASE+path,data=data,headers=headers)
    opener=build_opener(ProxyHandler({}),NoRedirect())
    with opener.open(request,timeout=15) as response:
        content=response.read(4*1024*1024+1)
    if len(content)>4*1024*1024:raise RuntimeError('Unexpected TC response size')
    result=json.loads(content)
    if type(result) is not dict:raise RuntimeError('Unexpected local TC response shape')
    return result


def process_info(pid):
    if os.name!='nt':raise RuntimeError('Normal console stop is Windows-only')
    script=('[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); '
        f'$tcChild=Get-CimInstance Win32_Process -Filter "ProcessId={pid}"; '
        'if(-not $tcChild){throw "TC process disappeared"}; '
        '$tcParent=Get-CimInstance Win32_Process -Filter "ProcessId=$($tcChild.ParentProcessId)"; '
        '$tcListeners=@(Get-NetTCPConnection -LocalPort 8909 -State Listen -ErrorAction Stop); '
        'if($tcListeners.Count -ne 1){throw "Expected one TC listener"}; '
        '@{pid=$tcChild.ProcessId;parent=$tcChild.ParentProcessId;'
        'command=$tcParent.CommandLine;listener=$tcListeners[0].OwningProcess}|ConvertTo-Json -Compress')
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
        capture_output=True,text=True,encoding='utf-8',timeout=15,check=True)
    return json.loads(result.stdout)


def checked(info,pid,root):
    if (type(info) is not dict or info.get('pid')!=pid or info.get('listener')!=pid
            or type(info.get('parent')) is not int or info['parent']<=0):
        raise RuntimeError('The expected TC process and listener were not verified')
    command=info.get('command')
    match=re.fullmatch(r'\s*(?:"([^"]+)"|(\S+))\s+-m\s+server\s*',command or '')
    expected=(root/'.venv/Scripts/python.exe').resolve()
    if not match or Path(match[1] or match[2]).resolve()!=expected:
        raise RuntimeError('The dedicated TC Python parent was not verified')
    return info['parent']


def normal_signal(pid,parent):
    if os.name!='nt':raise RuntimeError('Normal console stop is Windows-only')
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.FreeConsole()
    if not kernel.AttachConsole(pid):raise ctypes.WinError(ctypes.get_last_error())
    try:
        ids=(ctypes.c_ulong*16)()
        count=kernel.GetConsoleProcessList(ids,16)
        if not 0<count<=16 or set(ids[:count])-{os.getpid()}!={pid,parent}:
            raise RuntimeError('Unknown console owners; no signal sent')
        if not kernel.SetConsoleCtrlHandler(None,True):raise ctypes.WinError(ctypes.get_last_error())
        if not kernel.GenerateConsoleCtrlEvent(0,0):raise ctypes.WinError(ctypes.get_last_error())
        time.sleep(.25)
    finally:kernel.FreeConsole()


def wait_gone(pid,parent):
    until=time.monotonic()+15
    while time.monotonic()<until:
        result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
            f'@(Get-Process -Id {pid},{parent} -ErrorAction SilentlyContinue).Count'],
            capture_output=True,text=True,encoding='utf-8',timeout=5,check=True)
        if result.stdout.strip()=='0':return True
        time.sleep(.2)
    return False


def stop(root=ROOT,*,read=local,info=process_info,signal=normal_signal,wait=wait_gone,key=None):
    root=Path(root).resolve()
    state=read('/api/axefx3/state')
    workspace=state.get('workspace',{})
    pid=workspace.get('pid')
    if (workspace.get('contract')!='fx3-workspace-20261012'
            or Path(workspace.get('source_root','')).resolve()!=root
            or type(pid) is not int or pid<=0):
        raise RuntimeError('Port8909 is not this checkout; nothing stopped')
    parent=checked(info(pid),pid,root)
    if key is None:
        from fm9 import access
        key=access.key()
    if read('/api/controllers/disconnect',{},key).get('connected') is not False:
        raise RuntimeError('TC did not confirm Disconnect; no stop signal sent')
    if read('/api/controllers/state').get('connected') is not False:
        raise RuntimeError('MIDI release was not confirmed; no stop signal sent')
    if checked(info(pid),pid,root)!=parent:
        raise RuntimeError('TC parent changed; no stop signal sent')
    signal(pid,parent)
    if not wait(pid,parent):raise RuntimeError('Normal TC close did not finish; no forced fallback')
    return dict(completed=True,normal_ctrl_c=True,forced=False,hardware_written=False,
        source_root=str(root),revision=workspace.get('revision',''),pid=pid)


if __name__=='__main__':
    try:
        print(json.dumps(stop()))
    except (RuntimeError,OSError,ValueError,subprocess.SubprocessError) as error:
        print('TC was not forcibly stopped: '+str(error))
        raise SystemExit(1) from error
