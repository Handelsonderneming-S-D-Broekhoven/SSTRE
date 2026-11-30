# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
# SSTRE regression suite (POC-133): local game launcher. Needs the reference machine (GPU lock, watchdog, ledger).
# Dot-sourced by reg-run.ps1 after reg-lib.ps1. ASCII only (Windows PowerShell 5.1). Never run it inside a build folder.
#
# Encoded pitfalls (each has a detector in reg-lib.ps1 or a rule here):
#   persisted cvars       reset PersistentSymbols.ini from the pristine build before EVERY launch and verify (INV-PERSISTED-CVAR-LEAK)
#   NETRICSA at start     ESC is sent at -EscAt on every level; a missing scripted quicksave means game time never ran (INV-NO-HEARTBEAT)
#   scripted input        only none / esc-at-start are allowed inputs (manifest schema); no motion via cvars
#   PlayerMarker autosave the Quick folder is emptied before the run; the harness saves are told apart by the count of
#                         "Saved game:" lines before the first load (autosave + scripted = 2)
#   launch failures       no process / no log / no "started." is INVALID, never pass
#   stray game process    refuse to launch when a SeriousSam.exe is already running
#   Engine.dll identity   hash of the runtime Engine.dll must match the intended source (build or overlay)

$script:RegRoot   = if ($env:SSTRE_REG_ROOT) { $env:SSTRE_REG_ROOT } else { 'G:\sstre-tmp\reg' }
$script:TmpLib    = if ($env:SSTRE_TMP_LIB) { $env:SSTRE_TMP_LIB } else { 'G:\sstre-tmp\lib' }
$script:LockRoot  = if ($env:SSTRE_LOCK_ROOT) { $env:SSTRE_LOCK_ROOT } else { 'G:\sstre-tmp\locks' }

function Get-RegGameOf([string]$Launcher) { ($Launcher -replace '-Classic$', '') }   # TSE-Classic -> TSE

# Wait for the machine-wide quiet flag, but never for our own: a -Quiet ticket of the same owner (or the same
# process) raises quiet.txt itself, so waiting would deadlock (R1 Prepare-Fix defect, fixed here and in r1-compare).
function Wait-RegQuiet {
  param([string]$Owner = 'REG')
  $q = Join-Path $script:LockRoot 'quiet.txt'
  if (Test-Path -LiteralPath $q) {
    $t = Get-Content -LiteralPath $q -Raw
    if (($t -match ('owner=' + [regex]::Escape($Owner) + '\b')) -or ($t -match ('pid=' + $PID + '\b'))) { return 'own-quiet-ticket' }
  }
  & (Join-Path (Split-Path $script:LockRoot -Parent) 'gpu-lock.ps1') wait-quiet | Out-Null
  'waited'
}

function Test-RegLockHeld {
  param([string]$Owner)
  $f = Join-Path $script:LockRoot 'gpu\owner.txt'
  if (-not (Test-Path -LiteralPath $f)) { return $false }
  [bool]((Get-Content -LiteralPath $f -Raw) -match ('owner=' + [regex]::Escape($Owner) + '\b'))
}

# Own runtime copy of one launcher folder of a build. Bin is refreshed from the build on every call (+ optional Engine.dll overlay).
function Initialize-RegRuntime {
  param([string]$Build, [string]$Launcher, [string]$OverlayDll = '', [string]$Owner = 'REG')
  $src = Join-Path $Build $Launcher
  if (-not (Test-Path -LiteralPath (Join-Path $src 'Bin\SeriousSam.exe'))) { throw "no launcher $Launcher in $Build" }
  $rt = Join-Path $script:RegRoot "runtime\$Launcher"
  if ($rt -like 'G:\SSTRE-Builds*' -or $rt -like "$Build*") { throw 'never run inside the build folders' }
  $stamp = Join-Path $rt '.reg-source'
  if (-not ((Test-Path -LiteralPath $stamp) -and ((Get-Content -LiteralPath $stamp -Raw).Trim() -eq $src))) {
    [void](Wait-RegQuiet -Owner $Owner)
    robocopy $src $rt /MIR /NFL /NDL /NJH /NJS /NP /XD SaveGame /XF *.log | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy $src failed ($LASTEXITCODE)" }
    Set-Content -LiteralPath $stamp -Value $src -Encoding ascii
  }
  # SaveGame skeleton of the runtime copy: the harness always provides the folders (RDF-027 itself is tested on the build folder)
  foreach ($rel in (Get-RegSaveGameRequired)) { New-Item -ItemType Directory -Force (Join-Path $rt "SaveGame\$rel") | Out-Null }
  Copy-Item -Path (Join-Path $src 'Bin\*') -Destination (Join-Path $rt 'Bin') -Force
  $expected = Join-Path $src 'Bin\Engine.dll'
  if ($OverlayDll) { Copy-Item -LiteralPath $OverlayDll -Destination (Join-Path $rt 'Bin\Engine.dll') -Force; $expected = $OverlayDll }
  [pscustomobject]@{ runtime = $rt; reference = $src; expected_engine = $expected }
}

function Get-RegFileHash([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm MD5).Hash }

# Generated launch script. Only explicit, non-persistent settings. cmd_cmdOnTick is ALWAYS set (empty when unused).
function New-RegLaunchScript {
  param([string]$Runtime, [int]$Api, [string]$Tick, [string]$Launch)
  $inc = if ($Launch -and (Test-Path -LiteralPath (Join-Path $Runtime "Scripts\SSTRE\$Launch"))) { "include `"Scripts\SSTRE\$Launch`";" } else { '' }
@"
// SSTRE regression harness (generated)
$inc
sam_iGfxAPI=$Api;
sam_bFullScreen=0;
sam_iScreenSizeI=1600;
sam_iScreenSizeJ=900;
sam_bAutoPlayDemos=0;
ser_bEnumeration=0;
ga_strServer="127.0.0.1";
ga_strMSLegacy="127.0.0.1";
srt_bVSync=0;
cht_bGod=1; cht_bInvisible=1;
inp_fMouseSensitivity=0.0;
extern INDEX reg_iStep = 0;
cmd_cmdOnTick="$Tick";
"@
}

function Get-RegTickScript {
  param([string]$Name)
  switch ($Name) {
    # scripted quicksave at game time 20 s, quickload at 24 s (same-level reload = the RDF-026 path)
    'quickload-self' { 'if (cmd_tmTick>=20.0) { if (reg_iStep==0) { reg_iStep=1; gam_bQuickSave=1; } } if (cmd_tmTick>=24.0) { if (reg_iStep==1) { reg_iStep=2; gam_bQuickLoad=1; } }' }
    'none' { '' }
    default { throw "unknown tick script $Name" }
  }
}

Add-Type -AssemblyName System.Drawing
if (-not ('RegW' -as [type])) {
  Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public class RegW {
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
 [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
 [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L,T,R,B; } }
"@
}

function Save-RegShot([System.Diagnostics.Process]$P, [string]$File) {
  try {
    $P.Refresh(); $h = $P.MainWindowHandle; if ($h -eq [IntPtr]::Zero) { return $false }
    $r = New-Object RegW+RECT; [void][RegW]::GetWindowRect($h, [ref]$r); $w = $r.R - $r.L; $hh = $r.B - $r.T
    if ($w -le 0 -or $hh -le 0) { return $false }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh; $g = [System.Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
    [void][RegW]::PrintWindow($h, $dc, 2); $g.ReleaseHdc($dc); $g.Dispose(); $bmp.Save($File); $bmp.Dispose(); return $true
  } catch { return $false }
}

function Read-RegLogShared([string]$Path) {
  try {
    $fs = [IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite'); $sr = New-Object IO.StreamReader $fs
    $t = $sr.ReadToEnd(); $sr.Close(); $fs.Close(); return ($t -split "`r?`n")
  } catch { return @() }
}

# One game launch. Returns a facts object (see Get-RegInvalidCodes). Caller holds the GPU lock ticket.
# Spec: launcher, api (0 GL, 1 VK, 2 RT), level, tick (tick script name), esc_after_start (s after the level started, 0 = none), max_total_s,
#       dwell_after_load_s (0 = not a load test), dwell_total_s (alive probes)
function Invoke-RegGame {
  param($Spec, [string]$Build, [string]$OverlayDll, [string]$Tag, [string]$OutDir, [string]$Owner = 'REG')
  $facts = [ordered]@{ launched = $false; log_exists = $false; started = $false; exited = $false; exit_code = 0; wd_reason = ''
    saved_count = 0; saved_before_first_load = 0; loaded_count = 0; alive_after_load_s = $null; fatal_lines = @(); rtgl1_errors = 0
    stray_before_launch = $false; lock_ok = $false; persist_leak = $false; engine_hash_ok = $false; esc_sent = $false
    persist_dirty_before_reset = @(); engine_md5 = ''; elapsed_s = 0; shot = '' }
  New-Item -ItemType Directory -Force $OutDir | Out-Null
  $facts.lock_ok = Test-RegLockHeld -Owner $Owner
  $facts.stray_before_launch = [bool](Get-Process SeriousSam -ErrorAction SilentlyContinue)
  if (-not $facts.lock_ok -or $facts.stray_before_launch) { return [pscustomobject]$facts }   # do not launch; INVALID

  $rtInfo = Initialize-RegRuntime -Build $Build -Launcher $Spec.launcher -OverlayDll $OverlayDll -Owner $Owner
  $rt = $rtInfo.runtime; $bin = Join-Path $rt 'Bin'
  # --- isolation: persisted cvars
  $facts.persist_dirty_before_reset = @(Get-RegPersistLeaks -Runtime $rt -Reference $rtInfo.reference)
  [void](Reset-RegPersisted -Runtime $rt -Reference $rtInfo.reference)
  $facts.persist_leak = [bool](@(Get-RegPersistLeaks -Runtime $rt -Reference $rtInfo.reference).Count)
  # --- isolation: Engine.dll identity
  $facts.engine_md5 = Get-RegFileHash (Join-Path $bin 'Engine.dll')
  $facts.engine_hash_ok = ($facts.engine_md5 -eq (Get-RegFileHash $rtInfo.expected_engine))
  # --- empty Quick folders (PlayerMarker autosaves are counted per run)
  foreach ($d in (Get-ChildItem (Join-Path $rt 'SaveGame') -Directory -Recurse -Filter Quick -ErrorAction SilentlyContinue)) {
    Get-ChildItem $d.FullName -File -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue }
  $launch = @('Launch-OpenGL.ini', 'Launch-Vulkan.ini', 'Launch-RT.ini')[[int]$Spec.api]
  $script = New-RegLaunchScript -Runtime $rt -Api ([int]$Spec.api) -Tick (Get-RegTickScript $Spec.tick) -Launch $launch
  Set-Content -LiteralPath (Join-Path $rt 'Scripts\sstre_reg.ini') -Value $script -Encoding ascii
  $log = Join-Path $rt 'SeriousSam.log'
  for ($k = 0; (Test-Path -LiteralPath $log) -and $k -lt 30; $k++) { try { Remove-Item -LiteralPath $log -ErrorAction Stop } catch { Start-Sleep -Milliseconds 500 } }
  [void][RegW]::SetCursorPos([RegW]::GetSystemMetrics(0) - 1, [RegW]::GetSystemMetrics(1) - 1)
  $t0 = Get-Date; $p = $null
  try { $p = Start-Process -FilePath (Join-Path $bin 'SeriousSam.exe') -ArgumentList @('+script', 'Scripts\sstre_reg.ini', '+level', $Spec.level) -WorkingDirectory $bin -PassThru -ErrorAction Stop }
  catch { $facts.fatal_lines = @("launch exception: $($_.Exception.Message)"); return [pscustomobject]$facts }
  $facts.launched = $true
  $wd = & (Join-Path $script:TmpLib 'watchdog-start.ps1') -GamePid $p.Id -Log $log -Tag "REG-$Tag"
  $loadSeen = $null; $startSeen = $null; $lastRead = [datetime]::MinValue; $end = $null
  $maxTotal = [double]$Spec.max_total_s; $dwellLoad = [double]$Spec.dwell_after_load_s; $dwellTotal = [double]$Spec.dwell_total_s
  try {
    while ($true) {
      Start-Sleep -Milliseconds 300
      $el = ((Get-Date) - $t0).TotalSeconds
      if ($p.HasExited) { $end = Get-Date; break }
      if ($el -ge $maxTotal) { break }
      if ($el -gt 8) { $p.Refresh(); if ($p.MainWindowHandle -ne [IntPtr]::Zero) { [void][RegW]::SetForegroundWindow($p.MainWindowHandle) } }
      # ESC closes NETRICSA, which opens at level start and pauses the game. It must arrive AFTER the level started: sent while the level
      # is still loading (cold disk cache) it opens the game menu instead, and the game stays paused (seen in the first REG run).
      if ($Spec.esc_after_start -gt 0 -and -not $facts.esc_sent -and $null -ne $startSeen -and ((Get-Date) - $startSeen).TotalSeconds -ge $Spec.esc_after_start) {
        $p.Refresh(); $hk = $p.MainWindowHandle
        if ($hk -ne [IntPtr]::Zero) { [void][RegW]::SetForegroundWindow($hk); Start-Sleep -Milliseconds 400
          [void][RegW]::PostMessage($hk, 0x0100, [IntPtr]0x1B, [IntPtr]1); Start-Sleep -Milliseconds 80
          [void][RegW]::PostMessage($hk, 0x0101, [IntPtr]0x1B, [IntPtr]0xC0000001); $facts.esc_sent = $true }
      }
      if (((Get-Date) - $lastRead).TotalSeconds -ge 1.5 -and (Test-Path -LiteralPath $log)) {
        $lastRead = Get-Date
        $f = Get-RegLogFacts (Read-RegLogShared $log)
        if ($null -eq $startSeen -and $f.started) { $startSeen = Get-Date }
        if ($null -eq $loadSeen -and $f.loaded_count -ge 1) { $loadSeen = Get-Date }
      }
      if ($dwellLoad -gt 0 -and $null -ne $loadSeen -and ((Get-Date) - $loadSeen).TotalSeconds -ge $dwellLoad) { break }
      if ($dwellTotal -gt 0 -and $el -ge $dwellTotal) { break }
    }
    $facts.exited = $p.HasExited
    if ($facts.exited) { $facts.exit_code = [int]$p.ExitCode }
    if (-not $facts.exited) { $facts.shot = $(if (Save-RegShot $p (Join-Path $OutDir "$Tag.png")) { "$Tag.png" } else { '' }) }
    $endT = if ($end) { $end } else { Get-Date }
    if ($null -ne $loadSeen) { $facts.alive_after_load_s = [math]::Round(($endT - $loadSeen).TotalSeconds, 1) }
    $facts.elapsed_s = [math]::Round(($endT - $t0).TotalSeconds, 1)
    if (-not $facts.exited) { [void]$p.CloseMainWindow(); [void]$p.WaitForExit(10000) }
  } finally {
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; [void]$p.WaitForExit(15000) }
    $facts.wd_reason = [string](& (Join-Path $script:TmpLib 'watchdog-stop.ps1') $wd)
  }
  Start-Sleep -Milliseconds 800
  $L = Join-Path $OutDir "$Tag.log"
  if (Test-Path -LiteralPath $log) { Copy-Item -LiteralPath $log -Destination $L -Force; $facts.log_exists = $true }
  if ($facts.log_exists) {
    $lf = Get-RegLogFacts (Get-Content -LiteralPath $L)
    $facts.started = $lf.started; $facts.saved_count = $lf.saved_count; $facts.saved_before_first_load = $lf.saved_before_first_load
    $facts.loaded_count = $lf.loaded_count; $facts.fatal_lines = @($lf.fatal_lines); $facts.rtgl1_errors = $lf.rtgl1_errors
  }
  [pscustomobject]$facts
}

function Add-RegLedger {
  param([string]$Track = 'REG', [string]$Stage, [string]$Question, [string]$Revision, [string]$Config, [string]$Verdict, [string]$Evidence, [string]$Note, [double]$GpuMin)
  $lf = Join-Path $script:TmpLib 'ledger-add.ps1'
  if (-not (Test-Path -LiteralPath $lf)) { return '' }
  $res = switch ($Verdict) { 'pass' { 'pass' } 'fail' { 'fail' } default { 'inconclusive' } }
  try { & $lf -Track $Track -Stage $Stage -Question $Question -Revision $Revision -Config $Config -Result $res -Evidence $Evidence -Note $Note -GpuMinutes $GpuMin }
  catch { "ledger-add failed: $_" }
}
