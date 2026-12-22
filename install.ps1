# Compatibility entry point for existing PowerShell users. Setup owns all installs.
& {
    $ErrorActionPreference = "Stop"
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    if (-not [Environment]::Is64BitOperatingSystem) { throw "YTD requires 64-bit Windows." }

    $base = "https://github.com/jayantpatel06/ytd/releases/latest/download"
    $stage = Join-Path ([IO.Path]::GetTempPath()) ("ytd-setup-" + [guid]::NewGuid() + ".exe")
    Write-Host "Downloading YouTube Downloader Setup. Close any running copy of YTD."
    try {
        $expected = (New-Object Net.WebClient).DownloadString("$base/ytd-setup.exe.sha256").Trim()
        $request = [Net.WebRequest]::Create("$base/ytd-setup.exe")
        $response = $request.GetResponse()
        $source = $target = $null
        try {
            $source = $response.GetResponseStream()
            $target = [IO.File]::Open($stage, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
            $buffer = New-Object byte[] 131072
            $total = $response.ContentLength
            $next = 0
            while (($count = $source.Read($buffer, 0, $buffer.Length)) -gt 0) {
                $target.Write($buffer, 0, $count)
                $received = $target.Position
                if ($received -ge $next) {
                    $size = "{0:N1} MB" -f ($received / 1MB)
                    if ($total -gt 0) {
                        $percent = [math]::Floor(100 * $received / $total)
                        Write-Host "Downloading Setup... $percent% ($size)"
                        $next = $total * ([math]::Floor($percent / 10) + 1) / 10
                    } else {
                        Write-Host "Downloading Setup... $size"
                        $next = $received + 5MB
                    }
                }
            }
        } finally {
            if ($target) { $target.Dispose() }
            if ($source) { $source.Dispose() }
            $response.Dispose()
        }
        Write-Host "Verifying Setup checksum..."
        $sha = [Security.Cryptography.SHA256]::Create()
        $stream = [IO.File]::OpenRead($stage)
        try {
            $actual = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace("-", "")
        } finally {
            $stream.Dispose()
            $sha.Dispose()
        }
        if ($actual -ne $expected) {
            throw "Setup checksum mismatch. Keeping your previous installation."
        }
        Write-Host "Installing YouTube Downloader..."
        $setup = Start-Process -FilePath $stage -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-" -PassThru -Wait -WindowStyle Hidden
        if ($setup.ExitCode -ne 0) { throw "Setup failed. Close YTD and retry or run the Windows Setup wizard." }
    } finally {
        Remove-Item -LiteralPath $stage -ErrorAction SilentlyContinue
    }

    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{C8E32D56-8A34-4A82-9B56-F170E3A25A99}_is1'
    $dir = (Get-ItemProperty -LiteralPath $key -Name InstallLocation).InstallLocation.TrimEnd('\')
    $exe = Join-Path $dir "ytd.exe"
    if (!(Test-Path -LiteralPath $exe)) { throw "Could not locate YTD. Run Windows Setup to repair the installation." }
    if (($env:Path -split ";") -notcontains $dir) { $env:Path += ";$dir" }
    Write-Host "Installed $exe. To uninstall, use Windows Settings > Apps."
    if ($env:YTD_NO_LAUNCH -ne "1") {
        Start-Process -FilePath $exe -ArgumentList "--gui" -WorkingDirectory $dir -WindowStyle Normal
    }
}
