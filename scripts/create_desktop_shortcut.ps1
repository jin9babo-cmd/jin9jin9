param(
    [Parameter(Mandatory=$true)]
    [string]$ExePath
)

if (-not (Test-Path $ExePath)) {
    Write-Error "실행 파일을 찾을 수 없습니다: $ExePath"
    exit 1
}

$DesktopPath = [Environment]::GetFolderPath('Desktop')
$ShortcutPath = Join-Path $DesktopPath 'HRAnalist.lnk'

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $ExePath
$Shortcut.WorkingDirectory = Split-Path $ExePath
$Shortcut.IconLocation = "$ExePath,0"
$Shortcut.Description = 'HRAnalist 실행 바로가기'
$Shortcut.Save()

Write-Host "바탕화면 바로가기 생성 완료: $ShortcutPath"
