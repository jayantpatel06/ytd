# Install the standalone Windows release in the current user's profile.
& {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    if (-not [Environment]::Is64BitOperatingSystem) {
        throw "YTD requires 64-bit Windows."
    }

    $base = "https://github.com/jayantpatel06/ytd/releases/latest/download"
    $dir = Join-Path $env:LOCALAPPDATA "Programs\YTD"
    $exe = Join-Path $dir "ytd.exe"
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    $stage = Join-Path $dir ("download-" + [guid]::NewGuid() + ".exe")

    Write-Host "Downloading YouTube Downloader with Python, FFmpeg and Node.js..."
    try {
        $expected = (New-Object Net.WebClient).DownloadString("$base/ytd.exe.sha256").Trim()
        Invoke-WebRequest -Uri "$base/ytd.exe" -UseBasicParsing -OutFile $stage
        $sha = [Security.Cryptography.SHA256]::Create()
        $stream = [IO.File]::OpenRead($stage)
        try {
            $actual = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace("-", "")
        } finally {
            $stream.Dispose()
            $sha.Dispose()
        }
        if ($actual -ne $expected) {
            throw "Download checksum mismatch. Keeping your previous installation."
        }
        $probe = Start-Process -FilePath $stage -ArgumentList "--version" -PassThru -WindowStyle Hidden
        if (-not $probe.WaitForExit(120000) -or $probe.ExitCode -ne 0) {
            throw "The downloaded app could not start. Check available disk space and Windows compatibility. Keeping your previous installation."
        }
        if (Test-Path -LiteralPath $exe) {
            if (Get-Process ytd -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe }) {
                throw "Close YouTube Downloader and run the command again to update it."
            }
            [IO.File]::Replace($stage, $exe, "$stage.bak")
            Remove-Item -LiteralPath "$stage.bak" -ErrorAction SilentlyContinue
        } else {
            [IO.File]::Move($stage, $exe)
        }
    } finally {
        if (Test-Path -LiteralPath $stage) {
            Remove-Item -LiteralPath $stage
        }
    }

    foreach ($folder in "Desktop", "Programs") {
        try {
            $location = [Environment]::GetFolderPath($folder)
            if (!$location) { continue }
            $ws = New-Object -ComObject WScript.Shell
            $link = $ws.CreateShortcut((Join-Path $location "YouTube Downloader.lnk"))
            $link.TargetPath = $exe
            $link.WorkingDirectory = $dir
            $link.IconLocation = "$exe,0"
            $link.Save()
        } catch {
            Write-Warning "Installed the app, but could not create the $folder shortcut. You can run $exe."
        }
    }
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if (($userPath -split ";") -notcontains $dir) {
        try {
            [Environment]::SetEnvironmentVariable("Path", "$userPath;$dir".Trim(";"), "User")
        } catch {
            Write-Warning "Could not save PATH. Run $exe directly in new terminals."
        }
    }
    if (($env:Path -split ";") -notcontains $dir) {
        $env:Path += ";$dir"
    }

    Write-Host "Installed $exe. Open YouTube Downloader from Start or run ytd."
    if ($env:YTD_NO_LAUNCH -ne "1") {
        Start-Process -FilePath $exe -ArgumentList "--gui" -WorkingDirectory $dir -WindowStyle Normal
    }
}
