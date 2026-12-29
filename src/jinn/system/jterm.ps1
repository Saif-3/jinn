# The inside of Jinn's visible terminal on Windows. Jinn puts a command as N.cmd into the folder; it is shown, run, and
# what it printed is written back as N.out. Between two commands Saif can type his own ones.
param([string]$Room)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$Host.UI.RawUI.WindowTitle = "Jinn terminal"
$typed = ""
function Ask { Write-Host -NoNewline "PS $((Get-Location).Path)> " }
Set-Content "$Room\ready" $PID
Ask
while ($true) {
  $job = Get-ChildItem "$Room\*.cmd" -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -First 1
  if ($job) {
    $line = [IO.File]::ReadAllText($job.FullName); Remove-Item $job.FullName
    Write-Host $line; $code = 0; $out = @()
    try { Invoke-Expression $line 2>&1 | Tee-Object -Variable out | Out-Host; if (-not $?) { $code = 1 } elseif ($LASTEXITCODE) { $code = $LASTEXITCODE } } catch { Write-Host $_ -ForegroundColor Red; $out = @($_.ToString()); $code = 1 }
    $answer = @{ code = $code; folder = (Get-Location).Path; text = ($out | Out-String) } | ConvertTo-Json -Compress
    [IO.File]::WriteAllText("$Room\$($job.BaseName).new", $answer); Move-Item "$Room\$($job.BaseName).new" "$Room\$($job.BaseName).out"
    $global:LASTEXITCODE = 0; Ask
  } elseif ([Console]::KeyAvailable) {
    $line = Read-Host
    if ($line) { try { Invoke-Expression $line | Out-Host } catch { Write-Host $_ -ForegroundColor Red } }
    Ask
  } else { Start-Sleep -Milliseconds 120 }
}
