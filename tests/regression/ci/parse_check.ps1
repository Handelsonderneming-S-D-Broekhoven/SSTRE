# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
# CI: PowerShell syntax check of every script of the regression suite (no execution). Works in pwsh and Windows PowerShell 5.1.
# Exit 0 = all scripts parse; 1 = syntax errors.
param([string]$Root = '')
if (-not $Root) { $Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path) }
$bad = 0; $n = 0
foreach ($f in (Get-ChildItem -LiteralPath $Root -Recurse -Filter '*.ps1')) {
  $n++
  $tokens = $null; $errs = $null
  [void][System.Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$tokens, [ref]$errs)
  if ($errs -and $errs.Count) {
    $bad++
    foreach ($e in $errs) { "ERROR $($f.FullName):$($e.Extent.StartLineNumber): $($e.Message)" }
  }
}
"parse_check: $n script(s), $bad with syntax errors"
if ($bad) { exit 1 } else { exit 0 }
