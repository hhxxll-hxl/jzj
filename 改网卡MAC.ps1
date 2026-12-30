<#
.SYNOPSIS
    修改 Windows 网卡 MAC 地址（自动校验、失败提示回滚）

.DESCRIPTION
    通过写入网卡驱动键的 NetworkAddress 参数并重启适配器来修改 MAC。
    注意：并非所有驱动都支持；无线网卡和微软虚拟网卡通常不支持或只接受
    首字节带本地管理位（0x02）的地址。脚本会读取实际生效的 MAC 做校验。

.PARAMETER Mac
    目标 MAC，12 位十六进制，可带 - 或 : 分隔，例如 04D9C8C3A03C

.PARAMETER InterfaceAlias
    网卡名称，如 "以太网"、"WLAN"。省略时若只有一块网卡则自动选中。

.PARAMETER List
    只列出本机网卡及驱动是否支持改 MAC，不做任何修改。

.PARAMETER Revert
    清除指定网卡上手动设置的 MAC，恢复硬件原始地址。

.EXAMPLE
    .\改网卡MAC.ps1 -List

.EXAMPLE
    .\改网卡MAC.ps1 -Mac 04D9C8C3A03C -InterfaceAlias "以太网"

.EXAMPLE
    .\改网卡MAC.ps1 -Revert -InterfaceAlias "以太网"
#>
[CmdletBinding()]
param(
    [string]$Mac,
    [string]$InterfaceAlias,
    [switch]$List,
    [switch]$Revert
)

$ErrorActionPreference = 'Stop'
$ClassRoot = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}'

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    (New-Object Security.Principal.WindowsPrincipal $id).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-AdapterKey {
    param([string]$InterfaceGuid)
    Get-ChildItem $ClassRoot -ErrorAction SilentlyContinue | ForEach-Object {
        $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
        if ($p.PSObject.Properties.Name -contains 'NetCfgInstanceId' -and $p.NetCfgInstanceId -eq $InterfaceGuid) {
            $_.PSPath
        }
    } | Select-Object -First 1
}

function Test-KeySupportsNetworkAddress {
    param([string]$Key)
    Test-Path (Join-Path $Key 'Ndi\Params\NetworkAddress')
}

function Show-AdapterTable {
    Get-NetAdapter -ErrorAction SilentlyContinue |
        Where-Object { $_.MacAddress } |
        ForEach-Object {
            $key = Get-AdapterKey -InterfaceGuid $_.InterfaceGuid
            $support = if ($key -and (Test-KeySupportsNetworkAddress -Key $key)) { '是' }
                       elseif ($key) { '可能（驱动未声明参数）' }
                       else { '未知' }
            [pscustomobject]@{
                名称     = $_.Name
                描述     = $_.InterfaceDescription
                当前MAC  = $_.MacAddress
                状态     = $_.Status
                可改MAC  = $support
            }
        } | Format-Table -AutoSize
}

# ---------- 列表模式（不需要管理员） ----------
if ($List) {
    Show-AdapterTable
    return
}

if (-not (Test-Admin)) {
    Write-Host '需要管理员权限。请右键 PowerShell 选择“以管理员身份运行”，或在命令前加 Start-Process pwsh -Verb RunAs。' -ForegroundColor Yellow
    return
}

# ---------- 选网卡 ----------
$adapters = @(Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.MacAddress })
if ($InterfaceAlias) {
    $target = $adapters | Where-Object { $_.Name -eq $InterfaceAlias }
    if (-not $target) { Write-Host "找不到名为 $InterfaceAlias 的网卡。可用 -List 查看。" -ForegroundColor Red; return }
} else {
    if ($adapters.Count -eq 1) {
        $target = $adapters[0]
    } else {
        Write-Host '本机有多块网卡，请用 -InterfaceAlias 指定：' -ForegroundColor Yellow
        Show-AdapterTable
        return
    }
}

$key = Get-AdapterKey -InterfaceGuid $target.InterfaceGuid
if (-not $key) { Write-Host '未找到该网卡的驱动注册表键，无法修改。' -ForegroundColor Red; return }

Write-Host ("目标网卡: {0} ({1})" -f $target.Name, $target.InterfaceDescription)
Write-Host ("当前 MAC: {0}" -f $target.MacAddress)
Write-Host ("驱动键:   {0}" -f $key)

# ---------- 回滚 ----------
if ($Revert) {
    if ((Get-ItemProperty $key -ErrorAction SilentlyContinue).PSObject.Properties.Name -contains 'NetworkAddress') {
        Remove-ItemProperty -Path $key -Name 'NetworkAddress' -ErrorAction SilentlyContinue
        Write-Host '已删除 NetworkAddress，正在重启网卡...' -ForegroundColor Yellow
    } else {
        Write-Host '该网卡没有手动设置过 MAC，无需回滚。' -ForegroundColor Yellow
        return
    }
    Restart-NetAdapter -Name $target.Name -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 8
    $after = Get-NetAdapter -Name $target.Name
    Write-Host ("回滚后 MAC: {0}  状态: {1}" -f $after.MacAddress, $after.Status) -ForegroundColor Green
    return
}

if (-not $Mac) { Write-Host '请用 -Mac 指定目标地址，例如 -Mac 04D9C8C3A03C' -ForegroundColor Red; return }

# ---------- 校验 MAC 格式 ----------
$clean = ($Mac -replace '[^0-9A-Fa-f]', '').ToUpper()
if ($clean.Length -ne 12) {
    Write-Host "MAC 格式不对：需要 12 位十六进制，当前为 '$Mac'" -ForegroundColor Red
    return
}
$firstByte = [Convert]::ToByte($clean.Substring(0, 2), 16)
if ($firstByte -band 0x01) {
    Write-Host '警告：首字节最低位为 1，这是组播地址，几乎所有驱动都会拒绝。' -ForegroundColor Yellow
}
if (-not ($firstByte -band 0x02)) {
    Write-Host '提示：首字节未带本地管理位（0x02）。真实网卡一般能接受，微软虚拟网卡会拒绝。' -ForegroundColor DarkYellow
}

# ---------- 写入并重启 ----------
$original = (Get-ItemProperty $key -ErrorAction SilentlyContinue).NetworkAddress
New-ItemProperty -Path $key -Name 'NetworkAddress' -Value $clean -PropertyType String -Force | Out-Null
Write-Host ("已写入 NetworkAddress = {0}，正在重启网卡..." -f $clean) -ForegroundColor Yellow

Restart-NetAdapter -Name $target.Name -ErrorAction SilentlyContinue
if ($LASTEXITCODE -ne 0) {
    Disable-NetAdapter -Name $target.Name -Confirm:$false -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    Enable-NetAdapter -Name $target.Name -Confirm:$false -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 8

$after = Get-NetAdapter -Name $target.Name
$wanted = ($clean -replace '(..)(?=.)', '$1-').ToUpper()

Write-Host ''
if ($after.MacAddress -eq $wanted) {
    Write-Host ("成功：MAC 已变为 {0}（状态 {1}）" -f $after.MacAddress, $after.Status) -ForegroundColor Green
} else {
    Write-Host ("失败：写入后实际 MAC 仍是 {0}" -f $after.MacAddress) -ForegroundColor Red
    Write-Host '该驱动不接受这个地址（常见原因：驱动不支持 NetworkAddress，或要求首字节带本地管理位 0x02）。' -ForegroundColor Red
    if ($null -eq $original) {
        Remove-ItemProperty -Path $key -Name 'NetworkAddress' -ErrorAction SilentlyContinue
        Write-Host '已自动清除本次写入的值，网卡恢复原状。' -ForegroundColor Yellow
    } else {
        Set-ItemProperty -Path $key -Name 'NetworkAddress' -Value $original -ErrorAction SilentlyContinue
        Write-Host ("已恢复为原值 {0}。" -f $original) -ForegroundColor Yellow
    }
}
