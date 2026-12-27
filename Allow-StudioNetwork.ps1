#Requires -RunAsAdministrator
# Allow Studio on this PC's Wi-Fi subnet and Tailscale adapter only.
$ErrorActionPreference = 'Stop'
trap {
    Write-Error -Message $_.Exception.Message -ErrorAction Continue
    [System.IO.File]::WriteAllText((Join-Path $PSScriptRoot 'studio-firewall-error.txt'), $_.Exception.Message)
    exit 1
}
$pythonPath = 'C:\Python315\python.exe'
$port = 5077
$connections = @(
    @{ Name = 'WiFi'; Interface = 'Wi-Fi 2'; Local = '192.168.1.32'; Remote = '192.168.1.0/24' }
    @{ Name = 'Tailscale'; Interface = 'Tailscale'; Local = '100.105.82.70'; Remote = '100.64.0.0/10' }
)

$blockRules = @(Get-NetFirewallRule -PolicyStore PersistentStore -Direction Inbound -Enabled True -Action Block |
    Where-Object { $_.DisplayName -eq 'Python' } |
    Where-Object { ($_ | Get-NetFirewallApplicationFilter).Program -eq $pythonPath } |
    Where-Object {
        $filter = $_ | Get-NetFirewallPortFilter
        $filter.Protocol -eq 'TCP' -and $filter.LocalPort -eq 'Any'
    })
if ($blockRules.Count -gt 1) { throw 'Multiple Python block rules found. Review Windows Firewall before changing them.' }

foreach ($connection in $connections) {
    $ruleName = "YouTubeAutomationStudio-$($connection.Name)-TCP-$port"
    if (-not (Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue)) {
        New-NetFirewallRule -Name $ruleName -DisplayName $ruleName -Direction Inbound -Action Allow `
            -Program $pythonPath -Protocol TCP -LocalPort $port -Profile Private,Public `
            -InterfaceAlias $connection.Interface -LocalAddress $connection.Local `
            -RemoteAddress $connection.Remote -EdgeTraversalPolicy Block | Out-Null
    }
}
# An explicit block overrides allow rules. Preserve the block on every other TCP port.
foreach ($rule in $blockRules) {
    Set-NetFirewallRule -Name $rule.Name -Protocol TCP -LocalPort '1-5076','5078-65535'
}
Write-Output 'Studio firewall rules configured for TCP 5077.'
