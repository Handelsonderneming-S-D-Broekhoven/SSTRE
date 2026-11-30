# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
# SSTRE regression suite (POC-133): pure logic, no game, no GPU, no machine paths.
# Dot-sourced by reg-run.ps1 and selftest.ps1. ASCII only (Windows PowerShell 5.1 reads scripts as ANSI).
#
# Vocabulary
#   verdict  pass | fail | invalid
#            invalid = the run could not test what it claims to test (infrastructure, harness or isolation problem).
#            An invalid run is never reported as a pass and never as a product failure.
#   class    assertion = deterministic yes/no condition on logs, files or process state
#            heuristic = image/statistics based judgement with thresholds; advisory, never a gate by itself

# ---------------------------------------------------------------- log facts
# Parse SeriousSam.log lines into facts. Pure. Patterns come from real logs of the SSTRE builds.
function Get-RegLogFacts {
  param([string[]]$Lines)
  if (-not $Lines) { $Lines = @() }
  $f = [ordered]@{
    started                 = $false   # "  started." after "Starting session"
    saved_count             = 0        # "Saved game:" lines (PlayerMarker autosaves count too)
    loaded_count            = 0        # "Loaded game:" lines
    saved_before_first_load = 0
    rtgl1_errors            = 0
    fatal_lines             = @()      # crash / assertion text the engine itself wrote
  }
  foreach ($l in $Lines) {
    if ($l -match '^\s+started\.\s*$') { $f.started = $true }
    elseif ($l -match '^Saved game:') { $f.saved_count++; if ($f.loaded_count -eq 0) { $f.saved_before_first_load++ } }
    elseif ($l -match '^Loaded game:') { $f.loaded_count++ }
    if ($l -match 'RTGL1 error') { $f.rtgl1_errors++ }
    if ($l -match 'Unhandled exception|Access violation|\*\*\* FATAL|Fatal error|Assertion failed') { $f.fatal_lines += $l.Trim() }
  }
  [pscustomobject]$f
}

# ---------------------------------------------------------------- invalid-run detectors
# Facts fields (set by the harness): launched, log_exists, started, exited, exit_code, wd_reason, saved_before_first_load,
# loaded_count, alive_after_load_s, fatal_lines, stray_before_launch, lock_ok, persist_leak, engine_hash_ok.
# Rule fields: kind, expect_load, expect_saves_before_load, crash_before_start_is_fail, dwell_*.
function Get-RegRuleValue {
  param($Rule, [string]$Name, $Default)
  if ($null -ne $Rule -and $Rule.PSObject.Properties[$Name]) { return $Rule.$Name }
  $Default
}
function Get-RegInvalidCodes {
  param($Facts, $Rule)
  $c = @()
  $cbs = [bool](Get-RegRuleValue $Rule 'crash_before_start_is_fail' $false)
  $expLoad = [bool](Get-RegRuleValue $Rule 'expect_load' $false)
  $expSaves = [int](Get-RegRuleValue $Rule 'expect_saves_before_load' 0)
  # refused before launch: report only the precondition that failed
  if ($Facts.stray_before_launch) { $c += 'INV-STRAY-PROCESS' }          # another SeriousSam was running: shared input/cvars/GPU
  if (-not $Facts.lock_ok)        { $c += 'INV-NO-GPU-LOCK' }
  if ($c.Count) { return @($c) }
  if (-not $Facts.launched)        { $c += 'INV-LAUNCH-FAILED' }          # Start-Process threw / no process: must not look like a pass
  elseif (-not $Facts.log_exists)  { $c += 'INV-NO-LOG' }
  if ($Facts.persist_leak)         { $c += 'INV-PERSISTED-CVAR-LEAK' }    # 'persistent extern' / cmd_cmdOnTick leftovers
  if (-not $Facts.engine_hash_ok)  { $c += 'INV-ENGINE-MISMATCH' }        # runtime Engine.dll is not the intended one
  if ($Facts.launched -and $Facts.log_exists -and -not $Facts.started -and -not $cbs) { $c += 'INV-NEVER-STARTED' }
  if ($Facts.started -and $expLoad) {
    if ($Facts.saved_before_first_load -lt $expSaves) {
      # the scripted quicksave never happened: game time did not advance (NETRICSA open pauses the game) or the tick script did not run
      $c += 'INV-NO-HEARTBEAT'
    } elseif ($Facts.loaded_count -lt 1) {
      $c += 'INV-LOAD-NOT-TRIGGERED'
    }
  }
  @($c | Select-Object -Unique)
}

# ---------------------------------------------------------------- verdicts
function ConvertTo-RegExitHex { param([int]$Code) '0x{0:X8}' -f [BitConverter]::ToUInt32([BitConverter]::GetBytes($Code), 0) }
# Rule.kind: quickload (pass = alive dwell_after_load_s after "Loaded game:") | alive (pass = alive, started, no crash)
function Get-RegVerdict {
  param($Facts, $Rule)
  $inv = @(Get-RegInvalidCodes -Facts $Facts -Rule $Rule)
  if ($inv.Count) { return [pscustomobject]@{ verdict = 'invalid'; reasons = $inv } }
  $why = @()
  $crashed = $Facts.exited -and ($Facts.exit_code -ne 0)
  switch ($Rule.kind) {
    'quickload' {
      $dw = [double](Get-RegRuleValue $Rule 'dwell_after_load_s' 15)
      if ($crashed)                { $why += ('CRASH-AFTER-LOAD exit={0}' -f (ConvertTo-RegExitHex $Facts.exit_code)) }
      elseif ($Facts.exited)       { $why += 'EXIT-AFTER-LOAD clean exit before the dwell time' }
      if ($Facts.wd_reason)        { $why += "WATCHDOG $($Facts.wd_reason)" }
      if ($null -eq $Facts.alive_after_load_s -or $Facts.alive_after_load_s -lt $dw) { $why += "ALIVE-SHORT $($Facts.alive_after_load_s)s < ${dw}s" }
    }
    'alive' {
      if (-not $Facts.started)     { $why += 'CRASH-OR-HANG-BEFORE-START' }
      if ($crashed)                { $why += ('CRASH exit={0}' -f (ConvertTo-RegExitHex $Facts.exit_code)) }
      elseif ($Facts.exited)       { $why += 'EXIT clean exit before the dwell time' }
      if ($Facts.wd_reason)        { $why += "WATCHDOG $($Facts.wd_reason)" }
    }
    default { throw "unknown rule kind $($Rule.kind)" }
  }
  if (@($Facts.fatal_lines).Count) { $why += "LOG-FATAL $(@($Facts.fatal_lines)[0])" }
  if ($why.Count) { [pscustomobject]@{ verdict = 'fail'; reasons = $why } }
  else { [pscustomobject]@{ verdict = 'pass'; reasons = @() } }
}

# ---------------------------------------------------------------- RDF-027 savegame skeleton (static)
# The engine does not create these folders; a build without them cannot save.
function Get-RegSaveGameRequired {
  $r = @('Network\Quick', 'SplitScreen\Quick')
  0..7 | ForEach-Object { $r += ('Player{0}\Quick' -f $_) }
  $r
}
function Test-RegSaveGameLayout {
  param([Parameter(Mandatory)][string]$LauncherDir)
  $sg = Join-Path $LauncherDir 'SaveGame'
  if (-not (Test-Path -LiteralPath $sg -PathType Container)) { return @('SaveGame') }
  $missing = @()
  foreach ($rel in (Get-RegSaveGameRequired)) {
    if (-not (Test-Path -LiteralPath (Join-Path $sg $rel) -PathType Container)) { $missing += "SaveGame\$rel" }
  }
  $missing
}

# ---------------------------------------------------------------- persisted settings isolation
# PersistentSymbols.ini is rewritten by the game at exit and loaded at the next start. A run that leaves
# cmd_cmdOnTick or an A/B cvar in it contaminates the next run (incidents: LOAD v1, A/B cvars in LIGHT5).
function Get-RegPersistedValues {
  param([string]$Path)
  $h = @{}
  if (-not (Test-Path -LiteralPath $Path)) { return $h }
  foreach ($l in (Get-Content -LiteralPath $Path)) {
    if ($l -match '^\s*persistent\s+extern\s+(?:user\s+)?\S+\s+(\w+)\s*=\s*(.*?);?\s*$') { $h[$Matches[1]] = $Matches[2] }
  }
  $h
}
function Test-RegTickCmdEmpty {
  param([string]$Value)
  $v = $Value -replace '^\(CTString\)', ''
  ($v -eq '') -or ($v -eq '""')
}
# Descriptions of leaks: non-empty cmd_cmdOnTick, and (with a reference) every key that differs from it.
function Get-RegPersistLeaks {
  param([Parameter(Mandatory)][string]$Runtime, [string]$Reference = '')
  $leaks = @()
  $cur = Get-RegPersistedValues (Join-Path $Runtime 'Scripts\PersistentSymbols.ini')
  $ref = @{}
  if ($Reference) { $ref = Get-RegPersistedValues (Join-Path $Reference 'Scripts\PersistentSymbols.ini') }
  foreach ($k in $cur.Keys) {
    if ($k -eq 'cmd_cmdOnTick' -and -not (Test-RegTickCmdEmpty $cur[$k])) { $leaks += 'cmd_cmdOnTick non-empty'; continue }
    if ($Reference) {
      if (-not $ref.ContainsKey($k)) { $leaks += "$k (not in reference)" }
      elseif ($ref[$k] -ne $cur[$k]) { $leaks += "$k differs from reference" }
    }
  }
  $leaks
}
# Restore the persisted file from the reference (pristine build), or delete it when there is none.
function Reset-RegPersisted {
  param([Parameter(Mandatory)][string]$Runtime, [string]$Reference = '')
  $dst = Join-Path $Runtime 'Scripts\PersistentSymbols.ini'
  if ($Reference) {
    $src = Join-Path $Reference 'Scripts\PersistentSymbols.ini'
    if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination $dst -Force; return 'restored' }
  }
  if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Force }
  'deleted'
}

# ---------------------------------------------------------------- manifest helpers
function Read-RegManifest {
  param([Parameter(Mandatory)][string]$Path)
  Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json
}
