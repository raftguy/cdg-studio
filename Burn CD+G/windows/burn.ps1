# Burn CD+G for Windows: burns karaoke songs (MP3 + CDG pairs) to a CD-R that plays
# lyrics on CD+G machines. Start it by double-clicking "Burn CD+G (Windows).bat".
#
# 1. Put your songs in the "Songs to burn" folder next to the .bat file. Use the .zip files
#    CD+G Studio downloads, or .mp3 + .cdg pairs with matching names.
#    Songs go on the disc in name order; put 01, 02... in front of the names to choose.
# 2. Double-click "Burn CD+G (Windows).bat". Windows asks to let it make changes: it needs
#    administrator rights to talk to the CD burner directly.
#
# It uses cdrdao.exe from this folder (or downloads it from the CD+G Studio GitHub page if
# it's missing), installs ffmpeg the first time if you agree (with winget), finds your CD
# burner by itself, then burns. The disc image is built in a temporary folder and deleted
# afterwards.

# -PrepareOnly builds the disc image, checks it with cdrdao and lists drives without burning
# or asking anything (used by the automated Windows test).
param([string]$Root = "", [switch]$PrepareOnly)

$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Root) { $Root = Split-Path -Parent $Here }
$Songs = Join-Path $Root 'Songs to burn'
$Work = $null

$CdrdaoUrl = 'https://raw.githubusercontent.com/raftguy/cdg-studio/main/Burn%20CD%2BG/windows/cdrdao.exe'
$CdrdaoSha256 = '62aa5b939a0649fe8660b246a6be66559247ac63028b54071220eeae359662fb'

function Say([string]$t) { Write-Host $t }
function Head1([string]$t) { Write-Host ''; Write-Host $t -ForegroundColor White }
function Ask([string]$t) { return (Read-Host $t) }
function Bye([int]$code = 0) {
  if ($Work -and (Test-Path -LiteralPath $Work)) { Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue }
  if (-not $PrepareOnly) { Write-Host ''; [void](Read-Host 'Press Enter to close this window') }
  exit $code
}
function Yes([string]$r) { return $r -match '^(y|yes)$' }

# ---- administrator rights -------------------------------------------------------
# cdrdao sends commands straight to the drive, which Windows only allows for administrators.
$admin = $PrepareOnly -or ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
         ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
  Say 'Burn CD+G needs administrator rights to talk to your CD burner.'
  Say 'Windows will ask whether to allow it. Click Yes.'
  try {
    Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList @(
      '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$($MyInvocation.MyCommand.Path)`"", '-Root', "`"$Root`"")
    exit 0
  } catch {
    Say "It wasn't allowed, so nothing was burned."
    Bye 1
  }
}

$Host.UI.RawUI.WindowTitle = 'Burn CD+G'

# Clicking in a console window normally starts "Select" mode, which freezes the program
# until a key is pressed. Turn that off so a stray click can't pause a burn.
function Disable-QuickEdit {
  if ($env:OS -ne 'Windows_NT') { return }
  try {
    Add-Type -Namespace CdgCon -Name Native -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int h);
[DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m);
[DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);
'@
    $h = [CdgCon.Native]::GetStdHandle(-10)
    [uint32]$m = 0
    if ([CdgCon.Native]::GetConsoleMode($h, [ref]$m)) {
      $m = $m -bor 0x80                      # ENABLE_EXTENDED_FLAGS
      if ($m -band 0x40) { $m = $m - 0x40 }  # clear ENABLE_QUICK_EDIT_MODE
      [void][CdgCon.Native]::SetConsoleMode($h, $m)
    }
  } catch { }
}
Disable-QuickEdit
if (-not $PrepareOnly) { Clear-Host }
Head1 'Burn CD+G'

# ---- songs folder -----------------------------------------------------------------
if (-not (Test-Path -LiteralPath $Songs)) { New-Item -ItemType Directory -Path $Songs | Out-Null }
$any = Get-ChildItem -LiteralPath $Songs -Recurse -Depth 1 -File -ErrorAction SilentlyContinue |
       Where-Object { $_.Extension -in '.zip', '.mp3' } | Select-Object -First 1
if (-not $any) {
  Say 'Put your songs in the "Songs to burn" folder (it''s opening now), then double-click'
  Say 'Burn CD+G again. Use the .zip files from CD+G Studio, or .mp3 + .cdg pairs.'
  if (-not $PrepareOnly) { Start-Process explorer.exe -ArgumentList "`"$Songs`"" }
  Bye 0
}

# ---- tools ------------------------------------------------------------------------
function Update-PathFromRegistry {
  if ($env:OS -ne 'Windows_NT') { return }
  $m = [Environment]::GetEnvironmentVariable('Path', 'Machine')
  $u = [Environment]::GetEnvironmentVariable('Path', 'User')
  $env:Path = "$env:Path;$m;$u;$env:LOCALAPPDATA\Microsoft\WinGet\Links"
}

$Cdrdao = Join-Path $Here 'cdrdao.exe'
if (-not (Test-Path -LiteralPath $Cdrdao)) {
  Head1 'First-time setup'
  Say 'Burning needs a free tool called cdrdao (about 1.5 MB). Downloading it from the'
  Say 'CD+G Studio page on GitHub...'
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $tmp = "$Cdrdao.download"
    Invoke-WebRequest -UseBasicParsing -Uri $CdrdaoUrl -OutFile $tmp
    $sum = (Get-FileHash -Algorithm SHA256 -LiteralPath $tmp).Hash.ToLower()
    if ($sum -ne $CdrdaoSha256) { Remove-Item -LiteralPath $tmp -Force; throw "the download didn't match the expected file" }
    Move-Item -LiteralPath $tmp -Destination $Cdrdao -Force
  } catch {
    Say "cdrdao didn't download ($($_.Exception.Message))."
    Say 'Download cdrdao.exe from the "Burn CD+G\windows" folder on https://github.com/raftguy/cdg-studio'
    Say "and put it here: $Here"
    Bye 1
  }
}
try { Unblock-File -LiteralPath $Cdrdao -ErrorAction SilentlyContinue } catch { }

Update-PathFromRegistry
$Ffmpeg = (Get-Command ffmpeg -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if (-not $Ffmpeg) {
  Head1 'First-time setup'
  Say 'Reading the MP3 files needs a free tool called ffmpeg.'
  if ($PrepareOnly) { Say 'ffmpeg is missing.'; Bye 1 }
  if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
    Say 'Install it from https://www.gyan.dev/ffmpeg/builds/ (or with winget), make sure'
    Say 'ffmpeg.exe is on your PATH, then double-click Burn CD+G again.'
    Bye 1
  }
  $r = Ask 'Install ffmpeg now with winget? It can take a few minutes. [y/N]'
  if (-not (Yes $r)) { Say 'Okay, nothing was installed.'; Bye 1 }
  & winget.exe install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  Update-PathFromRegistry
  $Ffmpeg = (Get-Command ffmpeg -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if (-not $Ffmpeg) {
    $Ffmpeg = Get-ChildItem -Path "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter ffmpeg.exe -Recurse -ErrorAction SilentlyContinue |
              Select-Object -First 1 -ExpandProperty FullName
  }
  if (-not $Ffmpeg) { Say "ffmpeg didn't install. Try running:  winget install Gyan.FFmpeg"; Bye 1 }
}

# ---- build the disc image -----------------------------------------------------------
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -Language CSharp -TypeDefinition @'
using System;
using System.IO;
public static class CdgDisc {
  // One cdrdao track file: per sector, 2352 bytes of 16-bit big-endian stereo audio,
  // then 96 bytes of CD+G lyric data. At least 4 seconds (300 sectors) long.
  public static long WriteTrack(string pcmPath, string cdgPath, string outPath) {
    byte[] g = File.ReadAllBytes(cdgPath);
    long pcmLen = new FileInfo(pcmPath).Length;
    long sectors = Math.Max(Math.Max((pcmLen + 2351) / 2352, (g.LongLength + 95) / 96), 300);
    byte[] a = new byte[2352], s = new byte[96];
    using (FileStream pcm = File.OpenRead(pcmPath))
    using (FileStream o = new FileStream(outPath, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20)) {
      for (long i = 0; i < sectors; i++) {
        Array.Clear(a, 0, a.Length);
        int n = 0;
        while (n < a.Length) { int r = pcm.Read(a, n, a.Length - n); if (r <= 0) break; n += r; }
        o.Write(a, 0, a.Length);
        Array.Clear(s, 0, s.Length);
        long off = i * 96;
        if (off < g.LongLength) Array.Copy(g, off, s, 0, (int)Math.Min(96, g.LongLength - off));
        o.Write(s, 0, s.Length);
      }
    }
    return sectors;
  }
}
'@

function NaturalKey([string]$s) { return [regex]::Replace($s.ToLowerInvariant(), '\d+', { param($m) $m.Value.PadLeft(12, '0') }) }
function Sorted($items) { return @($items | Sort-Object { NaturalKey $_.Name }) }

Head1 'Getting the songs ready'
$Work = Join-Path ([IO.Path]::GetTempPath()) ('burncdg.' + [Guid]::NewGuid().ToString('N').Substring(0, 8))
$Src = Join-Path $Work 'src'
New-Item -ItemType Directory -Path $Src -Force | Out-Null

# Unzip CD+G Studio downloads; take loose pairs as they are.
$items = New-Object System.Collections.Generic.List[string]
foreach ($e in (Sorted (Get-ChildItem -LiteralPath $Songs))) {
  if (-not $e.PSIsContainer -and $e.Extension -eq '.zip') {
    $d = Join-Path $Src $e.BaseName
    $z = [IO.Compression.ZipFile]::OpenRead($e.FullName)
    try {
      foreach ($m in $z.Entries) {
        $base = $m.Name
        if ($base -and -not $base.StartsWith('.') -and ([IO.Path]::GetExtension($base).ToLower() -in '.mp3', '.cdg')) {
          New-Item -ItemType Directory -Path $d -Force | Out-Null
          [IO.Compression.ZipFileExtensions]::ExtractToFile($m, (Join-Path $d $base), $true)
        }
      }
    } finally { $z.Dispose() }
    if (Test-Path -LiteralPath $d) { foreach ($f in (Sorted (Get-ChildItem -LiteralPath $d -File))) { $items.Add($f.FullName) } }
  } elseif (-not $e.PSIsContainer) {
    $items.Add($e.FullName)
  } else {
    foreach ($f in (Sorted (Get-ChildItem -LiteralPath $e.FullName -File))) { $items.Add($f.FullName) }
  }
}

$noExt = { param($p) ([IO.Path]::Combine([IO.Path]::GetDirectoryName($p), [IO.Path]::GetFileNameWithoutExtension($p))).ToLower() }
$cdgs = @{}
foreach ($i in $items) { if ($i.ToLower().EndsWith('.cdg')) { $cdgs[(& $noExt $i)] = $i } }
$pairs = @()
foreach ($i in $items) {
  if ($i.ToLower().EndsWith('.mp3')) {
    $c = $cdgs[(& $noExt $i)]
    if ($c) { $pairs += ,@($i, $c) } else { Say "  Skipping $([IO.Path]::GetFileName($i)): no matching .cdg file" }
  }
}
if ($pairs.Count -eq 0) { Say 'No MP3 + CDG pairs found.'; Bye 1 }

$toc = @('CD_DA', '')
$total = 0
$n = 0
foreach ($p in $pairs) {
  $n++
  $mp3, $cdg = $p
  $pcm = Join-Path $Work 'decode.pcm'
  # Raw 16-bit big-endian 44.1 kHz stereo, the layout cdrdao expects.
  & $Ffmpeg -nostdin -v error -y -i $mp3 -f s16be -ar 44100 -ac 2 $pcm
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $pcm)) { Say "Couldn't read $([IO.Path]::GetFileName($mp3))."; Bye 1 }
  $name = 'track{0:D2}.bin' -f $n
  $sectors = [CdgDisc]::WriteTrack($pcm, $cdg, (Join-Path $Work $name))
  Remove-Item -LiteralPath $pcm -Force
  $total += $sectors
  $secs = [int][Math]::Floor($sectors / 75)
  Say ('  {0,2}. {1}  ({2}:{3:D2})' -f $n, [IO.Path]::GetFileNameWithoutExtension($mp3), [int][Math]::Floor($secs / 60), ($secs % 60))
  $toc += @('TRACK AUDIO RW', 'NO COPY', "DATAFILE `"$name`"", '')
}
[IO.File]::WriteAllText((Join-Path $Work 'disc.toc'), ($toc -join "`n"), (New-Object Text.ASCIIEncoding))
$mins = ($total + 150) / 75 / 60
Say ''
Say ('  Total: {0}:{1:D2} of 80:00' -f [int][Math]::Floor($mins), [int][Math]::Floor(($mins % 1) * 60))
if ($mins -gt 79.5) {
  Say '  That''s too long for one CD-R. Move some songs out of the folder and try again.'
  Bye 1
}

if ($PrepareOnly) {
  Push-Location -LiteralPath $Work
  & $Cdrdao show-toc disc.toc
  $ok = $LASTEXITCODE
  # read-test reads every track file the way a burn does, so it catches short reads.
  if ($ok -eq 0) { & $Cdrdao read-test disc.toc; $ok = $LASTEXITCODE }
  & cmd.exe /d /c "`"$Cdrdao`" scanbus 2>&1"
  Pop-Location
  if ($ok -ne 0) { Say 'cdrdao could not read the disc layout.'; Bye 1 }
  Say 'Disc image OK.'
  Bye 0
}

# ---- find the burner -----------------------------------------------------------------
# cdrdao reads its settings from HOME; point it somewhere harmless so it doesn't warn.
$env:HOME = $Work
function Find-Drives {
  $out = & cmd.exe /d /c "`"$Cdrdao`" scanbus 2>&1"
  $drives = @()
  foreach ($l in $out) {
    if ($l -match '^(.*\S) +: +([^,]+, *[^,]+),') { $drives += [pscustomobject]@{ Dev = $Matches[1]; Name = ($Matches[2] -replace '\s+', ' ') } }
  }
  return ,$drives
}
Head1 'Finding your CD burner'
while ($true) {
  $drives = Find-Drives
  if ($drives.Count -gt 0) { break }
  Say 'No CD burner found. Plug it in (straight into the computer if you can, not through a hub).'
  $r = Ask 'Press Enter to look again, or type Q to quit'
  if ($r -match '^q$') { Bye 1 }
}
if ($drives.Count -eq 1) {
  $Dev = $drives[0].Dev; Say "Found: $($drives[0].Name) ($Dev)"
} else {
  for ($i = 0; $i -lt $drives.Count; $i++) { Say ('  {0}. {1} ({2})' -f ($i + 1), $drives[$i].Name, $drives[$i].Dev) }
  $r = Ask "Which one? [1-$($drives.Count)]"
  $k = 0
  if (-not [int]::TryParse($r, [ref]$k) -or $k -lt 1 -or $k -gt $drives.Count) { Say 'That''s not one of the choices.'; Bye 1 }
  $Dev = $drives[$k - 1].Dev; Say "Using: $($drives[$k - 1].Name)"
}

# ---- burn -----------------------------------------------------------------------------
Set-Location -LiteralPath $Work
Head1 'Insert a blank CD-R'
Say 'Use a CD-R, not a CD-RW. If Windows asks what to do with the blank disc, close that message.'
[void](Ask 'Press Enter when it''s in')

Head1 'Ready to burn'
Say 'Press Enter to burn the disc.'
Say 'Type R first if an earlier disc from this drive played music with no lyrics (raw mode).'
$r = Ask 'Enter to burn, R for raw mode, Q to quit'
if ($r -match '^q$') { Bye 0 }
$extra = @()
if ($r -match '^r$') { $extra = @('--driver', 'generic-mmc-raw') }
# Runs cdrdao and turns its output into one status line that updates in place:
# what it's doing, a bar, MB written, time left and time so far.
function Format-Time([double]$secs) { $t = [int][Math]::Max(0, $secs); return ('{0}:{1:D2}' -f [int][Math]::Floor($t / 60), ($t % 60)) }
function Invoke-Burn([string[]]$cdArgs, [int]$songCount) {
  $psi = New-Object Diagnostics.ProcessStartInfo
  $psi.FileName = $Cdrdao
  $psi.Arguments = (($cdArgs | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join ' ')
  $psi.WorkingDirectory = $Work
  $psi.UseShellExecute = $false
  $psi.RedirectStandardError = $true
  $psi.RedirectStandardOutput = $true
  $p = [Diagnostics.Process]::Start($psi)
  $outTask = $p.StandardOutput.ReadToEndAsync()
  $log = New-Object Collections.Generic.List[string]
  $clock = [Diagnostics.Stopwatch]::StartNew()
  $phase = 'Getting the drive ready'
  $wrote = 0; $of = 0; $writeStart = $null; $song = 0; $shown = $false
  $width = 79
  try { $width = [Math]::Max(40, $Host.UI.RawUI.WindowSize.Width - 1) } catch { }
  $next = $p.StandardError.ReadLineAsync()
  while ($true) {
    if ($next.Wait(500)) {
      $line = $next.Result
      if ($null -eq $line) { break }
      $next = $p.StandardError.ReadLineAsync()
      if ($line.Trim()) { $log.Add($line) }
      if ($line -match 'Wrote (\d+) of (\d+) MB') {
        $wrote = [int]$Matches[1]; $of = [int]$Matches[2]
        if (-not $writeStart) { $writeStart = $clock.Elapsed.TotalSeconds }
        $phase = if ($song) { "Writing song $song of $songCount" } else { 'Writing' }
      } elseif ($line -match 'Writing track (\d+)') {
        $song = [int]$Matches[1]; $phase = "Writing song $song of $songCount"
      } elseif ($line -match 'Pausing 10 seconds') {
        $phase = 'Starting in a few seconds'
      } elseif ($line -match 'Power calibration|Executing power') {
        $phase = 'Calibrating the laser'
      } elseif ($line -match 'Flushing cache') {
        $phase = 'Finishing the disc (can take a minute or two)'; $wrote = $of
      } elseif ($line -match 'ERROR|[Ff]ailed|Cannot|Unable') {
        if ($shown) { Write-Host '' }
        Write-Host "  $($line.Trim())" -ForegroundColor Yellow
        $shown = $false
      }
    }
    $status = "  $phase"
    if ($of -gt 0) {
      $pct = [Math]::Min(1.0, $wrote / [double]$of)
      $bar = ('#' * [int][Math]::Round($pct * 20)).PadRight(20, '.')
      $status += ("  [{0}] {1,3}%  {2} of {3} MB" -f $bar, [int]($pct * 100), $wrote, $of)
      $spent = $clock.Elapsed.TotalSeconds - $writeStart
      if ($wrote -gt 0 -and $wrote -lt $of -and $spent -gt 3) { $status += "  about $(Format-Time (($of - $wrote) * $spent / $wrote)) left" }
    }
    $status += "  ($(Format-Time $clock.Elapsed.TotalSeconds))"
    if ($status.Length -gt $width) { $status = $status.Substring(0, $width) }
    Write-Host ("`r" + $status.PadRight($width)) -NoNewline
    $shown = $true
  }
  $p.WaitForExit()
  [void]$outTask.Wait(2000)
  Write-Host ''
  return [pscustomobject]@{ Code = $p.ExitCode; Log = $log }
}

# No test run: some drives treat cdrdao's --simulate as a real write and the disc ends up used.
while ($true) {
  Head1 'Burning'
  Say 'Leave the drive alone until the disc comes out. The light on the drive should be on or'
  Say ('blinking. A {0}-minute disc takes about {1} minutes.' -f [int][Math]::Ceiling($mins), [int][Math]::Ceiling($mins / 8 * 1.3 + 1.5))
  $res = Invoke-Burn (@('write', '--device', $Dev, '--speed', '8') + $extra + @('--eject', 'disc.toc')) $pairs.Count
  if ($res.Code -eq 0) {
    Head1 'Done! The disc should have come out of the drive.'
    Say 'Try the disc in your karaoke machine. If you hear music but the screen stays blank,'
    Say 'burn another disc and type R at the last step.'
    Set-Location -LiteralPath $env:TEMP
    Bye 0
  }
  Head1 'The burn didn''t finish.'
  Say 'Last messages from the burner:'
  $res.Log | Select-Object -Last 8 | ForEach-Object { Say "  $_" }
  Say ''
  Say 'What to do: if it stopped before writing (for example "Cannot setup device"),'
  Say 'the disc is still blank. Wait a few seconds after inserting it, close any message Windows'
  Say 'shows about the disc, or plug the drive straight into the computer. If it stopped partway,'
  Say 'use a new CD-R.'
  $r = Ask 'Try again? [y/N]'
  if (-not (Yes $r)) { Set-Location -LiteralPath $env:TEMP; Bye 1 }
  [void](Ask 'Put a blank CD-R in the drive, then press Enter')
}
