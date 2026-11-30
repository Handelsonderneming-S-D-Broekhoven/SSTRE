# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
# SSTRE regression suite runner (POC-133, owner directive #81). Windows PowerShell 5.1, ASCII only.
#
#   reg-run.ps1 -List
#   reg-run.ps1 -Select all -Kind static -Build G:\SSTRE-Builds\0.1.0-preview4 -Label preview4
#   reg-run.ps1 -Select REG-LOAD-001 -Kind hardware -Build <build> -Label preview4 [-Overlay 'TSE=<Engine.dll>;TFE=<Engine.dll>'] [-IncludeOptional]
#
# Static tests need no GPU. Hardware tests take ONE gpu-lock ticket for the whole invocation (gpu-lock.ps1 run -Owner REG, <= 30 min);
# run the runner detached via sstre_job.py for long selections. -NoLock = the caller already holds a ticket of the same -Owner.
# Output: <SSTRE_REG_ROOT>\results\<run>\results.json, one 'RESULT' line per test/cell, a final 'REG-DONE' line (job marker),
# ledger entries (track REG). Exit code 0 = every assertion outcome as expected and no invalid run; 1 otherwise.
# Heuristic tests are reported as ADVISORY and never change the exit code.
# Also writes <run> run-result.json (REG2 schema, provenance); -NoReg2 skips it.
param(
  [string]$Select = 'all',
  [ValidateSet('all', 'static', 'hardware')][string]$Kind = 'all',
  [string]$Build = '',
  [string]$Label = '',
  [string]$Overlay = '',
  [switch]$IncludeOptional,
  [switch]$IncludePlaceholders,
  [switch]$List,
  [switch]$NoLock,
  [switch]$NoLedger,
  [switch]$NoReg2,
  [string]$Owner = 'REG',
  [string]$Stage = 'dev',
  [string]$Manifest = '',
  [string]$ResultsRoot = '',
  [string]$ReferenceOverride = ''
)
$ErrorActionPreference = 'Continue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $here 'lib\reg-lib.ps1')
if (-not $Manifest) { $Manifest = Join-Path $here 'manifest.json' }
$m = Read-RegManifest $Manifest

if ($List) {
  foreach ($t in $m.tests) {
    $cells = if ($t.PSObject.Properties['cells']) { ($t.cells | ForEach-Object { $_.id }) -join ',' } else { '-' }
    '{0,-14} {1,-10} {2,-8} {3,-11} {4,-26} cells={5}  {6}' -f $t.id, $t.state, $t.kind, $t.class, ($t.defects -join ','), $cells, $t.title
  }
  return
}

. (Join-Path $here 'lib\reg-game.ps1')
if (-not $ResultsRoot) { $ResultsRoot = Join-Path $script:RegRoot 'results' }
if (-not $Label -and $Build) { $Label = (Split-Path $Build -Leaf) -replace '^0\.1\.0-', '' }
$runId = 'reg-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
$outDir = Join-Path $ResultsRoot $runId
New-Item -ItemType Directory -Force $outDir | Out-Null
$overlays = @{}
if ($Overlay) { foreach ($kv in ($Overlay -split ';')) { if ($kv) { $a = $kv -split '=', 2; $overlays[$a[0]] = $a[1] } } }
$revBase = if ($Label) { $Label } else { 'unlabelled' }
if ($overlays.Count) { $revBase += '+overlay(' + (($overlays.Keys | Sort-Object) -join ',') + ')' }
$ids = if ($Select -eq 'all') { @() } else { $Select -split ',' }
$sel = @($m.tests | Where-Object { ($ids.Count -eq 0 -or $ids -contains $_.id) -and ($Kind -eq 'all' -or $_.kind -eq $Kind) })
$results = New-Object System.Collections.ArrayList

function Get-Expect($cellOrCtl, [string]$lab) {
  $e = $cellOrCtl.expect
  if ($e -is [string]) { return $e }
  if ($e.PSObject.Properties['by_label'] -and $e.by_label -and $e.by_label.PSObject.Properties[$lab]) { return $e.by_label.$lab }
  $e.default
}
function Add-Result($t, [string]$cell, $verdict, [string]$expect, [string[]]$reasons, [string]$evidence, $facts) {
  $outcome = if ($verdict -eq 'invalid') { 'INVALID' } elseif ($verdict -eq $expect) { 'as-expected' } else { 'UNEXPECTED' }
  $known = ''
  if ($cell -and $t.PSObject.Properties['cells']) { $c = $t.cells | Where-Object { $_.id -eq $cell }; if ($c -and $c.PSObject.Properties['known_defect']) { $known = $c.known_defect } }
  if ($known -and $verdict -eq 'fail' -and $expect -eq 'fail') { $outcome = 'as-expected (known defect ' + $known + ' detected)' }
  $r = [ordered]@{ test = $t.id; cell = $cell; class = $t.class; state = $t.state; verdict = $verdict; expected = $expect; outcome = $outcome
    reasons = @($reasons); evidence = $evidence; label = $revBase; facts = $facts }
  [void]$results.Add([pscustomobject]$r)
  $adv = if ($t.class -eq 'heuristic') { ' ADVISORY' } else { '' }
  'RESULT {0}{1} class={2} verdict={3} expected={4} outcome={5}{6} reasons=[{7}]' -f $t.id, $(if ($cell) { "/$cell" } else { '' }), $t.class, $verdict, $expect, $outcome, $adv, ($reasons -join '; ')
  if (-not $NoLedger) {
    $cfg = "REG|$($t.id)|$cell|$revBase|$($t.class)"
    $note = "class=$($t.class) outcome=$outcome expected=$expect reasons=$($reasons -join '; ')"
    $lid = Add-RegLedger -Track $Owner -Stage $Stage -Question "$($t.id) $($t.title)" -Revision $revBase -Config $cfg -Verdict $verdict -Evidence $evidence -Note $note -GpuMin $(if ($t.kind -eq 'hardware') { 1.5 } else { 0 })
    if ($lid) { "  ledger=$lid" }
  }
}

function Resolve-Build([string]$b) { if (Test-Path -LiteralPath $b) { $b } else { Join-Path (Split-Path $Build -Parent) $b } }

# ------------------------------------------------------------------ static handlers
function Invoke-StaticSaveLayout($t) {
  if (-not $Build) { Add-Result $t '' 'invalid' 'pass' @('INV-NO-BUILD (-Build required)') '' $null; return }
  $bad = @()
  foreach ($l in $t.params.launchers) {
    $mis = @(Test-RegSaveGameLayout (Join-Path $Build $l))
    if ($mis.Count) { $bad += "$l missing: $($mis -join ', ')" }
  }
  Add-Result $t '' $(if ($bad.Count) { 'fail' } else { 'pass' }) 'pass' $bad $Build $null
  foreach ($c in @($t.controls)) {
    if (-not $c) { continue }
    $cb = Join-Path (Split-Path $Build -Parent) $c.build_id
    if (-not (Test-Path -LiteralPath $cb)) { Add-Result $t "control-$($c.build_id)" 'invalid' $c.expect @("control build not found: $($c.build_id)") '' $null; continue }
    $cbad = @(); foreach ($l in $t.params.launchers) { if (@(Test-RegSaveGameLayout (Join-Path $cb $l)).Count) { $cbad += $l } }
    Add-Result $t "control-$($c.build_id)" $(if ($cbad.Count) { 'fail' } else { 'pass' }) $c.expect @($(if ($cbad.Count) { "control detected defect in: $($cbad -join ', ')" } else { 'control build is clean: the check would NOT detect RDF-027' })) $cb $null
  }
}

function Invoke-StaticIsolation($t) {
  $bad = @()
  # (a) detector + reset on a throw-away runtime
  $tmp = Join-Path $env:TEMP ('reg-iso-' + [guid]::NewGuid().ToString('N')); $ref = Join-Path $tmp 'ref'; $rt = Join-Path $tmp 'rt'
  try {
    New-Item -ItemType Directory -Force "$ref\Scripts", "$rt\Scripts" | Out-Null
    $clean = "persistent extern user INDEX srt_bVSync=(INDEX)1;`r`npersistent extern user CTString cmd_cmdOnTick=`"`";`r`n"
    $dirty = "persistent extern user INDEX srt_bVSync=(INDEX)0;`r`npersistent extern user CTString cmd_cmdOnTick=`"if (cmd_tmTick>=5.0) { x=1; }`";`r`n"
    Set-Content "$ref\Scripts\PersistentSymbols.ini" $clean; Set-Content "$rt\Scripts\PersistentSymbols.ini" $dirty
    $l1 = @(Get-RegPersistLeaks -Runtime $rt -Reference $ref)
    if ($l1.Count -lt 2) { $bad += "detector missed a seeded leak ($($l1 -join '|'))" }
    [void](Reset-RegPersisted -Runtime $rt -Reference $ref)
    $l2 = @(Get-RegPersistLeaks -Runtime $rt -Reference $ref)
    if ($l2.Count) { $bad += "reset left leaks ($($l2 -join '|'))" }
  } finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
  # (b)+(c) on the build, when given
  if ($Build) {
    foreach ($l in $t.params.launchers) {
      $d = Join-Path $Build $l
      $v = Get-RegPersistedValues (Join-Path $d 'Scripts\PersistentSymbols.ini')
      if ($v.ContainsKey('cmd_cmdOnTick') -and -not (Test-RegTickCmdEmpty $v['cmd_cmdOnTick'])) { $bad += "$l reference PersistentSymbols.ini has a non-empty cmd_cmdOnTick" }
      foreach ($f in (Get-ChildItem (Join-Path $d 'Scripts\SSTRE') -Filter 'Launch-*.ini' -ErrorAction SilentlyContinue)) {
        if (Select-String -LiteralPath $f.FullName -Pattern 'persistent\s+extern' -Quiet) { $bad += "$l/$($f.Name) declares persistent state" }
      }
    }
  }
  Add-Result $t '' $(if ($bad.Count) { 'fail' } else { 'pass' }) 'pass' $bad $(if ($Build) { $Build } else { 'synthetic only' }) $null
}

function Invoke-StaticFixtures($t) {
  $out = & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $here 'selftest.ps1') 2>&1
  $code = $LASTEXITCODE
  $sf = Join-Path $outDir 'selftest.txt'; $out | Out-File $sf -Encoding ascii
  $reasons = if ($code -ne 0) { @($out | Where-Object { $_ -match 'FAIL' } | Select-Object -First 5 | ForEach-Object { "$_" }) } else { @() }
  Add-Result $t '' $(if ($code -eq 0) { 'pass' } else { 'fail' }) 'pass' $reasons $sf $null
}

# ------------------------------------------------------------------ hardware handlers
function Invoke-HwCells($t) {
  $cells = @($t.cells | Where-Object { $IncludeOptional -or -not ($_.PSObject.Properties['optional'] -and $_.optional) })
  foreach ($c in $cells) {
    $expect = Get-Expect $c $Label
    $apiNum = @{ opengl = 0; vulkan = 1; rt = 2 }[$c.api]
    $p = $t.params
    $spec = [pscustomobject]@{ launcher = $c.launcher; api = $apiNum; level = $c.level; tick = $p.tick; esc_after_start = [int]$p.esc_after_start_s
      max_total_s = [int]$p.max_total_s; dwell_after_load_s = $(if ($p.PSObject.Properties['dwell_after_load_s']) { [int]$p.dwell_after_load_s } else { 0 })
      dwell_total_s = $(if ($p.PSObject.Properties['dwell_total_s']) { [int]$p.dwell_total_s } else { 0 }) }
    $rule = if ($t.handler -eq 'game-quickload') {
      [pscustomobject]@{ kind = 'quickload'; expect_load = $true; expect_saves_before_load = [int]$p.expect_saves_before_load; dwell_after_load_s = [int]$p.dwell_after_load_s; crash_before_start_is_fail = $false }
    } else { [pscustomobject]@{ kind = 'alive'; expect_load = $false; crash_before_start_is_fail = $true } }
    $ov = $overlays[(Get-RegGameOf $c.launcher)]
    $tag = ("{0}-{1}-{2}" -f $t.id, $c.id, $runId)
    "=== $tag $(Get-Date -Format o) launcher=$($c.launcher) api=$($c.api) overlay=$([bool]$ov)"
    $facts = $null
    try { $facts = Invoke-RegGame -Spec $spec -Build $Build -OverlayDll $ov -Tag $tag -OutDir $outDir -Owner $Owner }
    catch { Add-Result $t $c.id 'invalid' $expect @("INV-HARNESS-ERROR $($_.Exception.Message)") '' $null; continue }
    $v = Get-RegVerdict -Facts $facts -Rule $rule
    $ev = if ($facts.log_exists) { Join-Path $outDir "$tag.log" } else { '' }
    Add-Result $t $c.id $v.verdict $expect $v.reasons $ev $facts
    "  facts: started=$($facts.started) saved=$($facts.saved_before_first_load) loaded=$($facts.loaded_count) aliveAfterLoad=$($facts.alive_after_load_s) exited=$($facts.exited) exit=$($facts.exit_code) wd=[$($facts.wd_reason)] esc=$($facts.esc_sent) engine=$($facts.engine_md5)"
  }
}

$handlers = @{
  'static-savegame-layout' = ${function:Invoke-StaticSaveLayout}; 'static-isolation' = ${function:Invoke-StaticIsolation}; 'static-fixtures' = ${function:Invoke-StaticFixtures}
  'game-quickload' = ${function:Invoke-HwCells}; 'game-alive' = ${function:Invoke-HwCells}
}

$body = {
  foreach ($t in $sel) {
    if ($t.state -ne 'active') {
      if ($IncludePlaceholders) { Add-Result $t '' 'invalid' 'pass' @("NOT-IMPLEMENTED $($t.state): $($t.exception)") '' $null }
      else { "SKIP $($t.id) $($t.state) (documented exception: $($t.exception))" }
      continue
    }
    $h = $handlers[$t.handler]
    if (-not $h) { Add-Result $t '' 'invalid' 'pass' @("INV-NO-HANDLER $($t.handler)") '' $null; continue }
    if ($t.kind -eq 'hardware' -and -not $Build) { Add-Result $t '' 'invalid' 'pass' @('INV-NO-BUILD (-Build required)') '' $null; continue }
    & $h $t
  }
}

$hw = @($sel | Where-Object { $_.kind -eq 'hardware' -and $_.state -eq 'active' })
if ($hw.Count -and -not $NoLock) {
  $lock = Join-Path (Split-Path $script:LockRoot -Parent) 'gpu-lock.ps1'
  & $lock run -Owner $Owner -Purpose "REG regression $($hw.id -join ',') label=$revBase" -Command $body
  if ($LASTEXITCODE -eq 2) { 'REG: GPU lock timeout, hardware tests NOT run' ; foreach ($t in $hw) { Add-Result $t '' 'invalid' 'pass' @('INV-NO-GPU-LOCK (queue timeout)') '' $null } }
} else { & $body }

$results | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $outDir 'results.json') -Encoding utf8
# REG2 (M1): the same results as a run-result document with provenance (reg2/schemas/run-result.schema.json). Advisory; never changes the exit code.
if (-not $NoReg2) {
  try {
    $py = (Get-Command python -ErrorAction Stop).Source
    $code = "import sys; sys.path.insert(0, sys.argv[1]); from reg2.cli import main; sys.exit(main(sys.argv[2:]))"
    $lab = if ($revBase) { $revBase } else { 'unlabelled' }
    & $py -I -c $code $here convert-reg --results (Join-Path $outDir 'results.json') --run-id $runId --label $lab --out (Join-Path $outDir 'run-result.json') 2>&1 | ForEach-Object { "  reg2: $_" }
  } catch { "  reg2: run-result not written ($($_.Exception.Message))" }
}
$assertBad = @($results | Where-Object { $_.class -eq 'assertion' -and $_.outcome -eq 'UNEXPECTED' }).Count
$inv = @($results | Where-Object { $_.verdict -eq 'invalid' }).Count
$advBad = @($results | Where-Object { $_.class -eq 'heuristic' -and $_.outcome -eq 'UNEXPECTED' }).Count
$ok = @($results | Where-Object { $_.outcome -like 'as-expected*' }).Count
"REG-DONE run=$runId label=$revBase as_expected=$ok unexpected=$assertBad invalid=$inv advisory_unexpected=$advBad results=$outDir\results.json"
if ($assertBad -or $inv) { exit 1 } else { exit 0 }
