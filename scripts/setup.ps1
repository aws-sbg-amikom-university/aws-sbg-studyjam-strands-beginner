# Sets up the project on Windows. Start it with setup.cmd, not directly.
# Safe to run again: it continues where it stopped and keeps agent/.env.
# Keep this file ASCII: Windows PowerShell misreads other characters.

$ErrorActionPreference = "Stop"
$Project = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Project

# Full paths, because relative ones fail in folders with [ ] in their name.
$VenvFolder = Join-Path $Project ".venv"
$VenvPython = Join-Path $VenvFolder "Scripts\python.exe"
# litellm is pinned to a version that needs Python 3.13 or older. The x86_64
# build also runs on ARM laptops, where some packages have no ARM version.
$PythonBuild = "cpython-3.13-windows-x86_64-none"
$PythonVersions = "3.13", "3.12", "3.11"

if (-not $env:UV_INSTALL_DIR) { $env:UV_INSTALL_DIR = Join-Path $env:USERPROFILE ".local\bin" }
# Copying is slower than hardlinking but also works inside OneDrive folders.
$env:UV_LINK_MODE = "copy"
# Be patient and gentle with slow or shared Wi-Fi.
$env:UV_HTTP_TIMEOUT = "300"
$env:UV_CONCURRENT_DOWNLOADS = "8"

$script:Uv = $null

function Write-Step($Text) { Write-Host "`n$Text" -ForegroundColor Cyan }

function Invoke-WithRetry($Problem, [scriptblock]$Action) {
    foreach ($Attempt in 1..3) {
        & $Action
        if ($LASTEXITCODE -eq 0) { return }
        # Campus networks and antivirus may use their own certificates.
        $env:UV_NATIVE_TLS = "1"
        $env:UV_SYSTEM_CERTS = "1"
        if ($Attempt -lt 3) {
            Write-Host "Belum berhasil, mencoba lagi ($($Attempt + 1)/3)..." -ForegroundColor Yellow
            Start-Sleep -Seconds (3 * $Attempt)
        }
    }
    throw $Problem
}

function Get-VenvVersion {
    # Empty when .venv is missing, broken, or copied from another computer.
    if (-not (Test-Path -LiteralPath $VenvPython)) { return "" }
    $ErrorActionPreference = "SilentlyContinue"
    $Version = & $VenvPython -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($LASTEXITCODE -ne 0) { return "" }
    return "$Version"
}

function Test-Uv($Path) {
    # True when this uv starts and is recent enough.
    $ErrorActionPreference = "SilentlyContinue"
    $Text = "$(& $Path --version 2>$null)"
    return ($Text -match "^uv (\d+\.\d+\.\d+)" -and [version]$Matches[1] -ge [version]"0.6.0")
}

function Find-Uv {
    $Candidates = @(Join-Path $env:UV_INSTALL_DIR "uv.exe")
    $OnPath = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($OnPath) { $Candidates = @($OnPath.Source) + $Candidates }
    foreach ($Path in $Candidates) {
        if ((Test-Path -LiteralPath $Path) -and (Test-Uv $Path)) { return $Path }
    }
    return $null
}

function Install-Uv {
    $ErrorActionPreference = "Continue"
    & "$PSHOME\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = 'Tls12'; irm https://astral.sh/uv/install.ps1 | iex" | Out-Host
    $Found = Find-Uv
    if ($Found) { return $Found }

    # Some networks block that site but allow Python's package index.
    $ErrorActionPreference = "SilentlyContinue"
    foreach ($Python in "py", "python") {
        if (-not (Get-Command $Python -ErrorAction SilentlyContinue)) { continue }
        & $Python -m pip install --user --quiet --upgrade uv 2>$null | Out-Host
        $Path = & $Python -c "import uv; print(uv.find_uv_bin())" 2>$null
        if ($Path -and (Test-Uv $Path)) { return $Path }
    }
    return $null
}

function Test-Computer {
    if (-not [Environment]::Is64BitOperatingSystem) {
        throw "Windows 32-bit tidak didukung. Pakai GitHub Codespaces atau berpasangan dengan teman."
    }
    $LongPaths = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -ErrorAction SilentlyContinue).LongPathsEnabled
    # The longest file in .venv adds 153 characters; Windows stops at 259.
    if ($LongPaths -ne 1 -and $Project.Length -gt 105) {
        throw "Lokasi folder terlalu panjang untuk Windows ($($Project.Length) huruf, maksimal 105). Tutup jendela ini, pindahkan folder project ke C:\studyjam, lalu jalankan setup dari sana."
    }
    try {
        $Probe = Join-Path $Project ".setup-test"
        [IO.File]::WriteAllText($Probe, "")
        Remove-Item -LiteralPath $Probe
    } catch {
        throw "Folder ini tidak bisa ditulisi. Pindahkan folder project ke C:\studyjam lalu ulangi."
    }
    $Drives = $Project, $env:LOCALAPPDATA | ForEach-Object { [IO.Path]::GetPathRoot($_) } | Select-Object -Unique
    foreach ($Drive in $Drives) {
        if ($Drive -notmatch "^[A-Za-z]:") { continue }
        $FreeGB = ([IO.DriveInfo]$Drive).AvailableFreeSpace / 1GB
        if ($FreeGB -lt 1) {
            throw ("Sisa ruang di drive {0} hanya {1:N1} GB. Kosongkan sampai minimal 1 GB lalu ulangi." -f $Drive, $FreeGB)
        }
    }
    if ($Project -match "OneDrive") {
        Write-Host "Catatan: folder ini ada di OneDrive. Kalau terasa lambat, pindahkan ke C:\studyjam." -ForegroundColor Yellow
    }
}

try {
    $VenvVersion = Get-VenvVersion

    Write-Step "[1/5] Memeriksa laptop dan uv"
    if ($PythonVersions -notcontains $VenvVersion) { Test-Computer }
    $script:Uv = Find-Uv
    if (-not $script:Uv) {
        Write-Host "Memasang uv (pengelola Python)..."
        $script:Uv = Install-Uv
        if (-not $script:Uv) { throw "uv tidak bisa dipasang. Periksa koneksi internet lalu ulangi." }
    }
    Write-Host "OK"

    Write-Step "[2/5] Menyiapkan Python"
    if ($PythonVersions -contains $VenvVersion) {
        Write-Host "Sudah ada, dilewati."
    } else {
        if (Test-Path -LiteralPath $VenvFolder) {
            Write-Host "Mengganti .venv lama yang tidak cocok."
            try {
                Remove-Item -LiteralPath $VenvFolder -Recurse -Force
            } catch {
                throw "Folder .venv sedang dipakai. Tutup VS Code dan terminal lain, lalu ulangi."
            }
        }
        try {
            Invoke-WithRetry "Python tidak bisa diunduh." { & $script:Uv venv --python $PythonBuild .venv }
        } catch {
            Write-Host "Mencoba Python yang sudah ada di laptop ini..."
            & $script:Uv venv --no-python-downloads --python ">=3.11,<3.14" .venv
            if ($LASTEXITCODE -ne 0) { throw "Python tidak bisa disiapkan. Periksa koneksi internet lalu ulangi." }
        }
    }

    Write-Step "[3/5] Memasang paket (pertama kali sekitar 100 MB, bisa beberapa menit)"
    # --python keeps packages out of any conda or other environment that is active.
    Invoke-WithRetry "Paket gagal dipasang. Periksa koneksi internet lalu ulangi; yang sudah terunduh tidak diulang." {
        & $script:Uv pip install --python $VenvPython -r requirements.txt
    }

    Write-Step "[4/5] Mengetes project"
    & $VenvPython run.py --check
    if ($LASTEXITCODE -ne 0) { throw "Tes gagal. Tunjukkan pesan di atas ke mentor." }

    Write-Step "[5/5] Mengisi agent/.env"
    & $VenvPython scripts\setup_env.py
    if ($LASTEXITCODE -ne 0) { throw "agent/.env belum bisa disiapkan. Tunjukkan pesan di atas ke mentor." }
} catch {
    Write-Host "`nSETUP GAGAL: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Aman untuk menjalankan setup lagi. Kalau tetap gagal, foto layar ini untuk mentor:"
    Write-Host "  Windows $([Environment]::OSVersion.Version) $env:PROCESSOR_ARCHITECTURE, waktu laptop $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    Write-Host "  uv: $script:Uv"
    Write-Host "  folder: $Project"
    exit 1
}
