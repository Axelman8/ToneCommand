param(
    [ValidateSet(8909)][int]$Port = 8909,
    [string]$SettingsDirectory = '',
    [switch]$Connect,
    [ValidateSet('','mk1','mk2')][string]$AxeFxVariant = '',
    [switch]$NoBrowser,
    [ValidateSet('Build','CurrentSound')][string]$Workspace = 'Build',
    [switch]$Stop
)
$ErrorActionPreference = 'Stop'
$tcSource = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$tcPython = Join-Path $tcSource '.venv\Scripts\python.exe'
$tcUrl = if ($Workspace -eq 'CurrentSound') { "http://127.0.0.1:$Port/" } else { "http://127.0.0.1:$Port/axefx3" }
$tcStateUrl = "http://127.0.0.1:$Port/api/axefx3/state"
$tcAIFlags = @('TONECOMMAND_AXEFX3_AI_3302','TONECOMMAND_AXEFX3_AI_TRANSITIONS_3302',
    'TONECOMMAND_AXEFX3_AI_MODELS_3302','TONECOMMAND_AXEFX3_AI_STAGED_MODELS_3302',
    'TONECOMMAND_AXEFX3_AI_BATCH_3302','TONECOMMAND_AXEFX3_AI_MULTIFAMILY_3302',
    'TONECOMMAND_AXEFX3_AI_GUITAR_BATCH_3302','TONECOMMAND_AXEFX3_AI_DYNACAB_3302')
$tcOtherWriterFlags = @('TONECOMMAND_AXEFX3_REVIEWED_AMP',
    'TONECOMMAND_AXEFX3_REVIEWED_AMP_BETA5','TONECOMMAND_AXEFX3_REVIEWED_AMP_3302',
    'TONECOMMAND_AXEFX3_REVIEWED_PHASER_3302','TONECOMMAND_AXEFX3_REVIEWED_DRIVE_3302',
    'TONECOMMAND_AXEFX3_REVIEWED_CHORUS_3302','TONECOMMAND_AXEFX3_REVIEWED_DELAY_3302',
    'TONECOMMAND_AXEFX3_REVIEWED_REVERB_3302','TONECOMMAND_AXEFX3_REVIEWED_COMPRESSOR_3302',
    'TONECOMMAND_AXEFX3_REVIEWED_GEQ_3302')
$tcExpectedProfile = if ($Workspace -eq 'CurrentSound') { 'StagedModelWriter' } else { '' }
if ($Workspace -eq 'CurrentSound' -and $AxeFxVariant -eq 'mk1') {
    throw 'The current-sound pilot is qualified on MK2 only. No process or MIDI port was opened.'
}
foreach ($tcFlag in @($tcAIFlags + $tcOtherWriterFlags)) {
    if ([Environment]::GetEnvironmentVariable($tcFlag,'Process') -eq '1' -and
        -not ($Workspace -eq 'CurrentSound' -and $tcFlag -eq 'TONECOMMAND_AXEFX3_AI_STAGED_MODELS_3302')) {
        throw "Conflicting explicit writer flag: $tcFlag. No settings were changed or second process started."
    }
}
if (-not (Test-Path -LiteralPath $tcPython)) { throw "Python environment missing: $tcPython" }
if ($Stop) {
    if ($Connect) { throw 'Stop and Connect are separate actions; no automatic restart.' }
    Push-Location -LiteralPath $tcSource
    try {
        & $tcPython -m tools.stop_tonecommand
        if ($LASTEXITCODE -ne 0) { throw 'Normal TC close refused. No process was forcibly stopped.' }
    } finally { Pop-Location }
    return
}
$tcFiles = @('server.py','fm9/planner.py','fm9/protocol.py','fm9/device.py',
    'fm9/ai_settings.py','fm9/access.py','fm9/owner_only.py','fm9/codex_boundary.py','fm9/codex_owned_process.py',
    'fm9/codex_text_runner.py','fm9/firmware_comparison.py','fm9/firmware_policy.py',
    'fm9/tone_review.py','config/tone_rules.md',
    'fm9/language.py','ui/languages/i18next.min.js','ui/languages/tc-language.js',
    'ui/languages/tc-language.css','ui/languages/nl.json','ui/languages/de.json',
    'ui/languages/en.json','ui/languages/template.json','ui/languages/manifest.json',
    'ui/axefx3.js','ui/axefx3.html','ui/index.html','ui/controllers.html','ui/controllers.js',
    'ui/axefx3-reviewed-edit.js',
    'devices/axefx3/data/fw33_amp_models.json',
    'devices/axefx3/data/rig_references.json',
    'devices/axefx3/data/firmware_baseline_3301.json',
    'devices/axefx3/data/fw33_cab_models.json','devices/axefx3/data/fw33_cab_probe.json',
    'devices/axefx3/data/fw33_drive_probe.json','devices/axefx3/data/fw33_effect_calibration.json',
    'devices/axefx3/data/official3301_drive_models.json',
    'devices/axefx3/data/fw33_zero_tempo_calibration.json',
    'devices/axefx3/data/fw33_inherited_controls.json',
    'devices/axefx3/data/fw33_legacy_zeros.json',
    'devices/axefx3/data/fw33_effect_models.json') + @(
    Get-ChildItem -LiteralPath (Join-Path $tcSource 'devices\axefx3') -File -Filter '*.py' |
        ForEach-Object { 'devices/axefx3/' + $_.Name })
function Get-TcSourceHash([string]$LiteralPath) {
    # Use the platform SHA256 implementation, not a module-discovered cmdlet.
    # PowerShell 5 launched from PowerShell 7 may inherit another PSModulePath.
    $tcHasher = [Security.Cryptography.SHA256]::Create()
    $tcStream = $null
    try {
        $tcStream = [IO.File]::OpenRead($LiteralPath)
        return ([BitConverter]::ToString($tcHasher.ComputeHash($tcStream))).Replace('-','').ToLowerInvariant()
    } finally {
        if ($null -ne $tcStream) { $tcStream.Dispose() }
        $tcHasher.Dispose()
    }
}
function Assert-TcWorkspace($State, $Listener) {
    if ($State.workspace.contract -ne 'fx3-workspace-20261012' -or
        $State.workspace.source_root -ne $tcSource -or
        $State.workspace.pid -ne $Listener.OwningProcess) {
        throw "Port $Port belongs to another or older TC checkout. Close that TC normally first. No second instance or automatic termination."
    }
    if ([string]$State.current_sound_profile -ne $tcExpectedProfile) {
        throw 'TC is already running in a different workspace mode. Close it normally first; no automatic restart or second instance.'
    }
    if (@($State.workspace.files.psobject.Properties).Count -ne $tcFiles.Count) {
        throw 'TC source-file set changed. Restart normally; do not reuse a partial update.'
    }
    foreach ($tcFile in $tcFiles) {
        $tcHash = Get-TcSourceHash (Join-Path $tcSource $tcFile)
        if ($State.workspace.files.$tcFile -ne $tcHash) {
            throw 'TC is running older imported code. Restart it normally before opening the updated workspace.'
        }
    }
}
if (Get-NetTCPConnection -LocalPort 8910 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 8910 is occupied. Close the other TC normally first; this launcher never starts or reuses a second workspace.'
}
$tcListener = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
if ($tcListener.Count -gt 1) { throw "Ambiguous listeners on port $Port. Nothing started." }
if ($tcListener.Count -eq 1) {
    try { $tcState = Invoke-RestMethod -Uri $tcStateUrl -TimeoutSec 5 }
    catch [System.Net.WebException] { throw "Port $Port is occupied by an older TC or another application. Close it normally first; nothing started." }
    Assert-TcWorkspace $tcState $tcListener[0]
} else {
    $tcLogs = Join-Path $tcSource 'backups\tc-runtime'
    New-Item -ItemType Directory -Path $tcLogs -Force | Out-Null
    $tcStamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffffffZ')
    $tcSavedEnv = @{}
    foreach ($tcKey in @('TONECOMMAND_SIM','PYTHONUTF8','TONECOMMAND_PORT','TONECOMMAND_DEVICE',
        'TONECOMMAND_AI_SETTINGS','TONECOMMAND_STORE_SLOTS_FILE','TONECOMMAND_USER_CABS','TONECOMMAND_NO_BROWSER',
        'TONECOMMAND_AXEFX3_AI_STAGED_MODELS_3302')) {
        $tcSavedEnv[$tcKey] = [Environment]::GetEnvironmentVariable($tcKey,'Process')
    }
    try {
        $env:TONECOMMAND_SIM = '0'
        $env:TONECOMMAND_NO_BROWSER = '1'
        $env:PYTHONUTF8 = '1'
        $env:TONECOMMAND_PORT = [string]$Port
        if ($Workspace -eq 'CurrentSound') { $env:TONECOMMAND_AXEFX3_AI_STAGED_MODELS_3302 = '1' }
        # Device choice/connection belongs to the GUI, not legacy FM9 startup.
        [Environment]::SetEnvironmentVariable('TONECOMMAND_DEVICE',$null,'Process')
        if ($SettingsDirectory) {
            $tcSettings = (Resolve-Path -LiteralPath $SettingsDirectory).Path
            foreach ($tcSetting in @(
                @('TONECOMMAND_AI_SETTINGS','ai_settings.json'),
                @('TONECOMMAND_STORE_SLOTS_FILE','store_slots.json'))) {
                $tcPath = Join-Path $tcSettings $tcSetting[1]
                if (-not (Test-Path -LiteralPath $tcPath -PathType Leaf)) {
                    throw "Existing settings file missing: $tcPath. Nothing copied or guessed."
                }
                [Environment]::SetEnvironmentVariable($tcSetting[0],$tcPath,'Process')
            }
            $tcOptionalNames = Join-Path $tcSettings 'user_cabs.json'
            [Environment]::SetEnvironmentVariable('TONECOMMAND_USER_CABS',
                $(if (Test-Path -LiteralPath $tcOptionalNames -PathType Leaf) { $tcOptionalNames } else { $null }), 'Process')
        }
        $tcProcess = Start-Process -FilePath $tcPython -ArgumentList @('-m','server') `
            -WorkingDirectory $tcSource -WindowStyle Hidden -PassThru `
            -RedirectStandardOutput (Join-Path $tcLogs "$tcStamp-out.log") `
            -RedirectStandardError (Join-Path $tcLogs "$tcStamp-error.log")
    } finally {
        foreach ($tcKey in $tcSavedEnv.Keys) {
            [Environment]::SetEnvironmentVariable($tcKey,$tcSavedEnv[$tcKey],'Process')
        }
    }
    $tcDeadline = [DateTime]::UtcNow.AddSeconds(25)
    $tcReady = $false
    while ([DateTime]::UtcNow -lt $tcDeadline) {
        if ($tcProcess.HasExited) { throw "TC exited. Inspect $tcLogs; do not start another instance." }
        try {
            $tcState = Invoke-RestMethod -Uri $tcStateUrl -TimeoutSec 2
            $tcReady = $true
        } catch [System.Net.WebException] { $tcReady = $false }
        if ($tcReady) { break }
        Start-Sleep -Milliseconds 200
    }
    if (-not $tcReady) { throw "TC readiness unknown. Inspect $tcLogs; no retry or second instance." }
    $tcListener = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
    if ($tcListener.Count -ne 1) { throw 'Single runtime listener not verified.' }
    Assert-TcWorkspace $tcState $tcListener[0]
}
Write-Host "TC FX3 $($tcState.workspace.revision): $tcSource"
Write-Host "Single workspace: $tcUrl (PID $($tcState.workspace.pid)). No hardware writes or automatic AI/build/Store."
$tcNeedsAccess = (-not $NoBrowser) -or ($Connect -and ($Workspace -eq 'CurrentSound' -or (-not $tcState.connected) -or
    ($AxeFxVariant -and $tcState.profile.variant -ne $AxeFxVariant)))
$tcAccessHeaders = @{}
if ($tcNeedsAccess) {
 $tcPriorSettings = [Environment]::GetEnvironmentVariable('TONECOMMAND_AI_SETTINGS','Process')
 try {
    if ($SettingsDirectory) {
        $env:TONECOMMAND_AI_SETTINGS = Join-Path $tcSettings 'ai_settings.json'
    }
    # Capture in memory only. Never print the access key or a keyed URL.
    $tcAccessKey = & $tcPython -c 'from fm9.access import key; print(key())'
    if ($LASTEXITCODE -ne 0 -or $tcAccessKey -notmatch '^[A-Za-z0-9_-]{43}$') {
        throw 'Local access key unavailable. Nothing connected or written.'
    }
 } finally {
    [Environment]::SetEnvironmentVariable('TONECOMMAND_AI_SETTINGS',$tcPriorSettings,'Process')
 }
 $tcAccessHeaders = @{'X-ToneCommand-Key'=$tcAccessKey}
}
if ($Connect) {
    if (Get-Process -Name 'Axe-Edit III' -ErrorAction SilentlyContinue) {
        throw 'TC is running, but Axe-Edit owns MIDI. Close Axe-Edit normally and connect in TC; no forced handoff.'
    }
    if ($Workspace -eq 'CurrentSound') {
        $tcCurrent = Invoke-RestMethod "http://127.0.0.1:$Port/api/state" -TimeoutSec 20
        if (-not $tcCurrent.connected -or -not $tcCurrent.ai_current_sound) {
            $tcSelected = Invoke-RestMethod "http://127.0.0.1:$Port/api/device/select" -Method Post -TimeoutSec 20 `
                -Headers $tcAccessHeaders -ContentType 'application/json' `
                -Body (ConvertTo-Json @{kind='axefx3';chassis='mk2'} -Compress)
            if (-not $tcSelected.ok) { throw 'Measured current-sound connection refused. Nothing sent.' }
            $tcCurrent = Invoke-RestMethod "http://127.0.0.1:$Port/api/state" -TimeoutSec 20
        }
        if (-not $tcCurrent.connected -or -not $tcCurrent.ai_current_sound -or
            $tcCurrent.device.axefx3.chassis -ne 'mk2') {
            throw 'Measured MK2 current-sound identity not verified. Nothing sent.'
        }
    } elseif (-not $tcState.connected) {
        $tcConnected = Invoke-RestMethod "http://127.0.0.1:$Port/api/controllers/connect" -Method Post -TimeoutSec 20 -Headers $tcAccessHeaders
        if (-not $tcConnected.connected) { throw 'Read-only MIDI connection not verified. TC remains running; nothing sent.' }
        $tcState = Invoke-RestMethod -Uri $tcStateUrl -TimeoutSec 20
    }
    if ($Workspace -eq 'Build' -and $AxeFxVariant -and $tcState.profile.variant -ne $AxeFxVariant) {
        $tcProfile = Invoke-RestMethod "http://127.0.0.1:$Port/api/axefx3/profile" -Method Post -TimeoutSec 10 `
            -Headers $tcAccessHeaders `
            -ContentType 'application/json' -Body (ConvertTo-Json @{variant=$AxeFxVariant} -Compress)
        if ($tcProfile.hardware_written) { throw 'Unexpected hardware write from local profile choice.' }
    }
}
if (-not $NoBrowser) {
    $tcChrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
    if (Test-Path -LiteralPath $tcChrome) {
        $tcAccessUrl = "${tcUrl}?key=$tcAccessKey"
        Start-Process -FilePath $tcChrome -ArgumentList $tcAccessUrl -WindowStyle Hidden
    } else { Write-Host "Chrome not found. Open $tcUrl in your browser." }
}
