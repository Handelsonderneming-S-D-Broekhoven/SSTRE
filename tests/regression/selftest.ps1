# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
# Selftest of the regression harness logic (REG-HARNESS-001). No game, no GPU, no machine paths. ASCII only (PS 5.1).
# Exit 0 = all checks passed. Every check prints PASS/FAIL.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $here 'lib\reg-lib.ps1')
$script:fails = 0
function Check([string]$name, [bool]$cond, [string]$detail = '') {
  if ($cond) { "PASS $name" } else { "FAIL $name $detail"; $script:fails++ }
}
function Logf([string]$n) { Get-RegLogFacts (Get-Content -LiteralPath (Join-Path $here "fixtures\logs\$n")) }
function Mk($lf, $over) {
  $f = [ordered]@{ launched = $true; log_exists = $true; started = $lf.started; exited = $false; exit_code = 0; wd_reason = ''
    saved_before_first_load = $lf.saved_before_first_load; loaded_count = $lf.loaded_count; alive_after_load_s = $null
    fatal_lines = @($lf.fatal_lines); stray_before_launch = $false; lock_ok = $true; persist_leak = $false; engine_hash_ok = $true }
  foreach ($k in $over.Keys) { $f[$k] = $over[$k] }
  [pscustomobject]$f
}
$ql = [pscustomobject]@{ kind = 'quickload'; expect_load = $true; expect_saves_before_load = 2; dwell_after_load_s = 15; crash_before_start_is_fail = $false }
$al = [pscustomobject]@{ kind = 'alive'; expect_load = $false; crash_before_start_is_fail = $true }

# --- log facts
$ok = Logf 'quickload-ok.txt'
Check 'logfacts started/saved/loaded' ($ok.started -and $ok.saved_before_first_load -eq 2 -and $ok.loaded_count -eq 1)
Check 'logfacts paused log has only the autosave' ((Logf 'paused-autosave-only.txt').saved_count -eq 1)
Check 'logfacts never-started' (-not (Logf 'never-started.txt').started)
Check 'logfacts fatal text' (@((Logf 'fatal.txt').fatal_lines).Count -eq 1)

# --- quickload verdicts (the RDF-026 detector)
$v = Get-RegVerdict (Mk $ok @{ alive_after_load_s = 20.0 }) $ql
Check 'quickload alive after load = pass' ($v.verdict -eq 'pass') ($v.reasons -join ';')
$v = Get-RegVerdict (Mk $ok @{ exited = $true; exit_code = -1073741819; alive_after_load_s = 0.4 }) $ql
Check 'quickload crash 0xC0000005 after load = fail' ($v.verdict -eq 'fail' -and ($v.reasons -join ';') -match 'CRASH-AFTER-LOAD exit=0xC0000005') ($v.reasons -join ';')
$v = Get-RegVerdict (Mk $ok @{ wd_reason = 'HUNG'; exited = $true; exit_code = 1; alive_after_load_s = 9.0 }) $ql
Check 'quickload watchdog kill after load = fail' ($v.verdict -eq 'fail' -and ($v.reasons -join ';') -match 'WATCHDOG')
$v = Get-RegVerdict (Mk $ok @{ alive_after_load_s = 4.0 }) $ql
Check 'quickload alive too short = fail (not pass)' ($v.verdict -eq 'fail')
$v = Get-RegVerdict (Mk $ok @{ exited = $true; exit_code = 0; alive_after_load_s = 3.0 }) $ql
Check 'quickload clean exit before dwell = fail' ($v.verdict -eq 'fail')
$v = Get-RegVerdict (Mk $ok @{ alive_after_load_s = 20.0; fatal_lines = @('Unhandled exception') }) $ql
Check 'engine fatal text = fail' ($v.verdict -eq 'fail')

# --- invalid-run detectors (known pitfalls)
$pa = Logf 'paused-autosave-only.txt'
$v = Get-RegVerdict (Mk $pa @{ alive_after_load_s = $null }) $ql
Check 'NETRICSA pause (no scripted save, no load) = invalid NO-HEARTBEAT' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-NO-HEARTBEAT') ($v.reasons -join ';')
$twoSaves = Mk $ok @{ loaded_count = 0 }
$v = Get-RegVerdict $twoSaves $ql
Check 'scripted save happened but no load = invalid LOAD-NOT-TRIGGERED' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-LOAD-NOT-TRIGGERED') ($v.reasons -join ';')
$v = Get-RegVerdict (Mk $ok @{ launched = $false; log_exists = $false; started = $false }) $ql
Check 'launch failure = invalid LAUNCH-FAILED' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-LAUNCH-FAILED')
$v = Get-RegVerdict (Mk $ok @{ log_exists = $false; started = $false }) $ql
Check 'no log = invalid NO-LOG' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-NO-LOG')
$v = Get-RegVerdict (Mk (Logf 'never-started.txt') @{ exited = $true; exit_code = -1 }) $ql
Check 'never started (quickload test) = invalid NEVER-STARTED' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-NEVER-STARTED')
$v = Get-RegVerdict (Mk $ok @{ persist_leak = $true; alive_after_load_s = 20.0 }) $ql
Check 'persisted cvar leak = invalid, never pass' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-PERSISTED-CVAR-LEAK')
$v = Get-RegVerdict (Mk $ok @{ stray_before_launch = $true; alive_after_load_s = 20.0 }) $ql
Check 'stray game process = invalid' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-STRAY-PROCESS')
$v = Get-RegVerdict (Mk $ok @{ lock_ok = $false; alive_after_load_s = 20.0 }) $ql
Check 'no GPU lock = invalid' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-NO-GPU-LOCK')
$v = Get-RegVerdict (Mk $ok @{ engine_hash_ok = $false; alive_after_load_s = 20.0 }) $ql
Check 'wrong Engine.dll = invalid' ($v.verdict -eq 'invalid' -and $v.reasons -contains 'INV-ENGINE-MISMATCH')

# --- alive probe (crash/hang detection)
$v = Get-RegVerdict (Mk $ok @{}) $al
Check 'alive probe: started and alive = pass' ($v.verdict -eq 'pass') ($v.reasons -join ';')
$v = Get-RegVerdict (Mk (Logf 'never-started.txt') @{ exited = $true; exit_code = -1073741819 }) $al
Check 'alive probe: crash before start = fail (not invalid)' ($v.verdict -eq 'fail')
$v = Get-RegVerdict (Mk $ok @{ wd_reason = 'UNIFORM' }) $al
Check 'alive probe: watchdog kill = fail' ($v.verdict -eq 'fail')
$v = Get-RegVerdict (Mk (Logf 'fatal.txt') @{}) $al
Check 'alive probe: engine fatal text = fail' ($v.verdict -eq 'fail')

# --- RDF-027 layout
$tmp = Join-Path $env:TEMP ('reg-self-' + [guid]::NewGuid().ToString('N'))
try {
  $good = Join-Path $tmp 'good'; $bad = Join-Path $tmp 'bad'; $none = Join-Path $tmp 'none'
  foreach ($r in (Get-RegSaveGameRequired)) { New-Item -ItemType Directory -Force (Join-Path $good "SaveGame\$r") | Out-Null }
  foreach ($r in (Get-RegSaveGameRequired | Where-Object { $_ -notlike 'SplitScreen*' })) { New-Item -ItemType Directory -Force (Join-Path $bad "SaveGame\$r") | Out-Null }
  New-Item -ItemType Directory -Force (Join-Path $none 'SaveGame') | Out-Null
  Check 'savegame layout complete = no findings' (@(Test-RegSaveGameLayout $good).Count -eq 0)
  Check 'savegame layout missing SplitScreen detected' (@(Test-RegSaveGameLayout $bad).Count -eq 1)
  Check 'savegame layout empty SaveGame detected (Preview3 case)' (@(Test-RegSaveGameLayout $none).Count -eq 10)
  Check 'savegame layout absent SaveGame detected' (@(Test-RegSaveGameLayout (Join-Path $tmp 'absent')).Count -eq 1)
  # --- persisted settings
  $ref = Join-Path $tmp 'ref'; $rt = Join-Path $tmp 'rt'; New-Item -ItemType Directory -Force "$ref\Scripts", "$rt\Scripts" | Out-Null
  Set-Content "$ref\Scripts\PersistentSymbols.ini" "persistent extern user INDEX srt_bVSync=(INDEX)1;`r`npersistent extern user CTString cmd_cmdOnTick=`"`";"
  Set-Content "$rt\Scripts\PersistentSymbols.ini" "persistent extern user INDEX srt_bVSync=(INDEX)0;`r`npersistent extern user CTString cmd_cmdOnTick=`"if (cmd_tmTick>=5.0) { a=1; }`";"
  Check 'persist leak detector finds A/B cvar and cmd_cmdOnTick' (@(Get-RegPersistLeaks -Runtime $rt -Reference $ref).Count -eq 2)
  Check 'persist leak without reference still flags cmd_cmdOnTick' (@(Get-RegPersistLeaks -Runtime $rt).Count -eq 1)
  [void](Reset-RegPersisted -Runtime $rt -Reference $ref)
  Check 'persist reset restores the reference' (@(Get-RegPersistLeaks -Runtime $rt -Reference $ref).Count -eq 0)
} finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }

"selftest: failures=$($script:fails)"
if ($script:fails) { exit 1 } else { exit 0 }
