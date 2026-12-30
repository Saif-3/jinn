# What the programs on Windows tell about their own buttons, fields and tabs (UI Automation, part of Windows).
# One JSON wish on stdin, one JSON answer on stdout.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$T = [System.Windows.Automation.ControlType]
$wish = [Console]::In.ReadToEnd() | ConvertFrom-Json
$roles = @{}
foreach ($p in @(@($T::Button, 'button'), @($T::SplitButton, 'button'), @($T::Edit, 'field'), @($T::ComboBox, 'field'), @($T::TabItem, 'tab'), @($T::Hyperlink, 'link'), @($T::MenuItem, 'menu'), @($T::CheckBox, 'switch'), @($T::RadioButton, 'switch'), @($T::Slider, 'slider'), @($T::ListItem, 'item'), @($T::TreeItem, 'item'), @($T::DataItem, 'item'), @($T::Document, 'page'))) { $roles[$p[0].Id] = $p[1] }
function Answer($what) { $what | ConvertTo-Json -Depth 6 -Compress; exit 0 }
try { $top = $A::FromHandle([IntPtr][int64]$wish.window) } catch { Answer @{ error = 'gone' } }
$kinds = @($roles.Keys | ForEach-Object { New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::LookupById($_)) })
$look = New-Object System.Windows.Automation.AndCondition((New-Object System.Windows.Automation.OrCondition([System.Windows.Automation.Condition[]]$kinds)), (New-Object System.Windows.Automation.PropertyCondition($A::IsOffscreenProperty, $false)))
$keep = New-Object System.Windows.Automation.CacheRequest
foreach ($p in @($A::NameProperty, $A::ControlTypeProperty, $A::BoundingRectangleProperty, $A::HasKeyboardFocusProperty, $A::IsEnabledProperty, $A::IsPasswordProperty, $A::HelpTextProperty)) { $keep.Add($p) }
$on = $keep.Activate()
$all = $top.FindAll([System.Windows.Automation.TreeScope]::Descendants, $look)
$on.Dispose()
$rows = New-Object System.Collections.ArrayList
$things = @{}
$n = 0
foreach ($e in $all) {
  if ($n -ge 1500) { break }
  $c = $e.Cached; $r = $c.BoundingRectangle; $role = $roles[$c.ControlType.Id]
  $name = if ($c.Name) { $c.Name } else { $c.HelpText }
  if ($r.IsEmpty -or $r.Width -lt 2 -or $r.Height -lt 2 -or (-not $name -and $role -notin @('field', 'page'))) { continue }
  if ($c.IsPassword) { $role = 'password' }
  $one = [ordered]@{ name = "$name".Substring(0, [Math]::Min(160, "$name".Length)); role = $role; x = [int]$r.X; y = [int]$r.Y; w = [int]$r.Width; h = [int]$r.Height; way = @($n) }
  if ($c.HasKeyboardFocus) { $one.focus = $true }
  if (-not $c.IsEnabled) { $one.off = $true }
  if ($role -eq 'tab') { try { if ($e.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Current.IsSelected) { $one.on = $true } } catch {} }
  if ($role -eq 'page') { try { $one.url = $e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value } catch {} }
  [void]$rows.Add($one); $things[$n] = $e; $n++
}
if ($wish.do -eq 'read') { if ($n) { Answer @{ frame = @(0, 0, 0, 0); screen = $true; rows = @($rows) } } else { Answer @{ error = 'silent' } } }
$at = -1
for ($i = 0; $i -lt $n; $i++) { if ($rows[$i].name -eq $wish.name -and $rows[$i].role -eq $wish.role -and ($at -lt 0 -or $i -eq $wish.way[0])) { $at = $i } }
if ($at -lt 0) { Answer @{ error = 'gone' } }
$e = $things[$at]
if ($wish.do -eq 'focus') { $e.SetFocus(); Answer @{ done = $true } }
if ($wish.do -eq 'write') { $e.SetFocus(); try { $e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($wish.text); Answer @{ done = $true } } catch { Answer @{ error = 'it cannot be written into this way' } } }
foreach ($way in @(@([System.Windows.Automation.InvokePattern]::Pattern, 'Invoke'), @([System.Windows.Automation.SelectionItemPattern]::Pattern, 'Select'), @([System.Windows.Automation.TogglePattern]::Pattern, 'Toggle'), @([System.Windows.Automation.ExpandCollapsePattern]::Pattern, 'Expand'))) {
  try { $e.GetCurrentPattern($way[0]).($way[1])(); Answer @{ done = $true; how = $way[1].ToLower() } } catch {}
}
Answer @{ error = 'it cannot be pressed this way' }
