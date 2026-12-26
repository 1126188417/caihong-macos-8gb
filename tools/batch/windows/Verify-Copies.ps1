# Offline only. No device access, extraction, network or execution of backup contents.
[CmdletBinding(DefaultParameterSetName='Check')]
param(
    [Parameter(Mandatory,ParameterSetName='Check')][string]$Root,
    [Parameter(Mandatory,ParameterSetName='Test')][switch]$SelfTest
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$pin='ba07ec4656693bb2a7d94f88fd2855ee50c4e49e940206b933a18cd23ac2a05f'
$groups=@('BOOT','R10','R11','R11B','R11C')
$parts=@('uefi','boot','dtbo','vendor_boot','recovery','init_boot','vbmeta','vbmeta_system','vbmeta_vendor')
function Test-CopySet([string]$Base,[string]$BootHash) {
    $seen=@{}
    foreach($label in $groups) {
        $dir=Join-Path $Base $label
        $files=@(Get-ChildItem -LiteralPath $dir -File -Force)
        $zips=@($files | Where-Object { $_.Extension -ieq '.zip' })
        if($zips.Count -ne 1){throw "$label ZIP_COUNT"}
        $zip=$zips[0]
        $hash=(Get-FileHash -Algorithm SHA256 -LiteralPath $zip.FullName).Hash
        if($seen.ContainsKey($hash)){throw "$label DUPLICATE"}
        $seen[$hash]=$true
        if($label -eq 'BOOT') {
            if($hash -ne $BootHash){throw 'BOOT HASH'}
        } else {
            $sums=@($files | Where-Object { $_.Name -ieq ($zip.Name+'.sha256') -or $_.Name -ieq 'SHA256.txt' -or $_.Name -ieq ($zip.BaseName+'.sha256') })
            if($sums.Count -ne 1 -or $sums[0].Length -gt 4096){throw "$label SIDECAR"}
            $line=([System.IO.File]::ReadAllText($sums[0].FullName)).Trim()
            if($line -notmatch '^([0-9a-f]{64})(?:[ \t]+\*?([^\r\n]+))?$'){throw "$label FORMAT"}
            if($hash -ne $Matches[1]){throw "$label HASH"}
            if($Matches.ContainsKey(2) -and $Matches[2] -cne $zip.Name){throw "$label NAME"}
        }
        $archive=[IO.Compression.ZipFile]::OpenRead($zip.FullName)
        try {
            if($archive.Entries.Count -eq 0){throw "$label EMPTY"}
            if($label -eq 'BOOT'){
                if($archive.Entries.Count -ne 19 -or !$archive.GetEntry('manifest.json')){throw 'BOOT MANIFEST'}
                foreach($part in $parts){
                    foreach($slot in 'a','b'){
                        $entry=$archive.GetEntry($part+'_'+$slot+'.img')
                        if(!$entry -or $entry.Length -lt 1){throw 'BOOT PART'}
                    }
                }
            }
        } finally { $archive.Dispose() }
        Write-Output "$label MATCH"
    }
}
if(!$SelfTest){
    Test-CopySet $Root $pin
    Write-Output 'COPY_HASHES_MATCH only. Check source identities and personal files separately. Recovery untested.'
    exit 0
}
$tmp=Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
try {
    foreach($label in $groups){
        $folder=Join-Path $tmp $label
        $src=Join-Path $folder 'src'
        [void][IO.Directory]::CreateDirectory($src)
        [IO.File]::WriteAllText((Join-Path $src 'manifest.json'),$label)
        if($label -eq 'BOOT'){
            foreach($part in $parts){foreach($slot in 'a','b'){
                [IO.File]::WriteAllText((Join-Path $src ($part+'_'+$slot+'.img')),'fixture')
            }}
        }
        $path=Join-Path $folder 'fixture.zip'
        [IO.Compression.ZipFile]::CreateFromDirectory($src,$path)
        $sum=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
        if($label -eq 'BOOT'){$testPin=$sum}
        [IO.File]::WriteAllText(($path+'.sha256'),"$sum  fixture.zip")
    }
    function Expect-Failure([string]$Expected,[string]$Digest){
        try { Test-CopySet $tmp $Digest | Out-Null }
        catch { if($_.Exception.Message -eq $Expected){return}; throw }
        throw "Missed $Expected"
    }
    if(@(Test-CopySet $tmp $testPin).Count -ne 5){throw 'Missing records'}
    Expect-Failure 'BOOT HASH' $pin
    [IO.File]::WriteAllText(($path+'.sha256'),"$sum  wrong.zip")
    Expect-Failure 'R11C NAME' $testPin
    [IO.File]::WriteAllText(($path+'.sha256'),$sum)
    [IO.File]::AppendAllText($path,'changed')
    Expect-Failure 'R11C HASH' $testPin
    Remove-Item -LiteralPath ($path+'.sha256')
    Expect-Failure 'R11C SIDECAR' $testPin
    Remove-Item -LiteralPath $path
    Expect-Failure 'R11C ZIP_COUNT' $testPin
    Write-Output 'PASS copy fixtures 1 positive 5 negative'
} finally {
    if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Recurse -Force}
}
