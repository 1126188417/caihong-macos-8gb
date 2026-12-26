#requires -Version 5.1
# Windows: only devices and whitelisted getvar; no boot or write verb.
[CmdletBinding()]
param([switch]$SelfTest,[string]$Fastboot,[string]$File,[string]$ExpectedSHA256,
      [ValidateRange(0,600)][int]$ObserveSeconds=0)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$fields=@('product','current-slot','is-userspace','unlocked','max-download-size')
function Utc { [DateTime]::UtcNow.ToString('o') }
function Require($condition,[string]$why) { if(!$condition){throw $why} }
function Identity([string]$text) {
    $rows=@($text -split '\r?\n' | Where-Object {$_.Trim()})
    if(!$rows.Count){return ''}
    Require ($rows.Count -eq 1 -and $rows[0] -cmatch '^([a-zA-Z0-9_.:]{1,96})\s+fastboot\s*$') 'ambiguous-device'
    return $Matches[1]
}
function Field([string]$key,[string]$stdout,[string]$stderr) {
    Require ($fields -ccontains $key) 'unknown-key'
    $s=$stdout+"`n"+$stderr
    Require ($s -notmatch '(?im)FAILED|^\s*fastboot:\s*error|unknown variable|waiting for') 'query-error'
    # Never join a missing value to the next line, including across the stream boundary.
    $rx='(?i)^[ \t]*(?:\(bootloader\)[ \t]*)?'+[regex]::Escape($key)+':[ \t]*(.*)$'
    $values=@(foreach($line in ($s -split '\r\n|\r|\n')){
        if($line -match $rx){
            $value=$Matches[1].Trim()
            Require ($value.Length -gt 0) 'missing-or-conflicting'
            $value
        }
    })
    Require ($values.Count -eq 1) 'missing-or-conflicting'
    return $values[0]
}
function CheckFields($v,[long]$bytes) {
    Require ($v.product -ceq 'pineapple') 'product'
    Require ($v.'current-slot' -ceq 'b') 'slot'
    Require ($v.'is-userspace' -ceq 'no') 'not-bootloader'
    Require ($v.unlocked -ceq 'yes') 'locked-or-unknown'
    $n=[string]$v.'max-download-size'
    if($n -match '^0x[0-9a-f]{1,16}$'){$cap=[Convert]::ToUInt64($n.Substring(2),16)}
    elseif($n -cmatch '^[0-9]{1,19}$'){$cap=[Convert]::ToUInt64($n,10)}
    else{throw 'invalid-limit'}
    Require ($cap -gt 0 -and $bytes -gt 0 -and [uint64]$bytes -le $cap) 'size'
    return $cap
}
function FileCheck([string]$path,[string]$pin){
    Require ($pin -cmatch '^[0-9A-Fa-f]{64}$') 'missing-digest'
    $item=Get-Item -LiteralPath $path
    Require (!$item.PSIsContainer -and $item.Length -gt 0) 'invalid-file'
    $actual=(Get-FileHash -Algorithm SHA256 -LiteralPath $item.FullName).Hash
    Require ($actual -eq $pin) 'hash-mismatch'
    return $item.Length
}
function Transition([string]$expected,[string]$seen,[string]$last){
    if(!$seen){return 'absent'}
    Require ($seen -ceq $expected) 'different-device'
    if($last -eq 'absent'){return 'reappeared'}
    return 'present'
}
function Record($dest,$query,$row){
    [ordered]@{utc=(Utc);query=$query;exitCode=$row.exitCode;stdout=$row.stdout;stderr=$row.stderr} |
        ConvertTo-Json -Compress | Add-Content -LiteralPath $dest -Encoding UTF8
}
function InvokeRead([string]$query,[string]$serial=''){
    if($query -ceq 'devices'){$line='devices'}else{
        Require ($fields -ccontains $query -and $serial -cmatch '^[a-zA-Z0-9_.:]{1,96}$') 'blocked-command'
        $line="-s $serial getvar $query"
    }
    $p=New-Object System.Diagnostics.Process
    $p.StartInfo.FileName=$exe
    $p.StartInfo.Arguments=$line
    $p.StartInfo.UseShellExecute=$false
    $p.StartInfo.CreateNoWindow=$true
    $p.StartInfo.RedirectStandardOutput=$true
    $p.StartInfo.RedirectStandardError=$true
    try{
        [void]$p.Start()
        $o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
        $done=$p.WaitForExit(8000)
        if(!$done){$p.Kill();[void]$p.WaitForExit(2000)}
        Require ($o.Wait(2000) -and $e.Wait(2000)) 'capture-timeout'
        $row=@{stdout=$o.Result;stderr=$e.Result;exitCode=$(if($done){$p.ExitCode}else{-1})}
        Record $log $query $row
        Require ($done -and $row.exitCode -eq 0) 'command-failed-or-timed-out'
        return $row
    }finally{$p.Dispose()}
}
function Device {
    $r=InvokeRead 'devices'
    Require (!$r.stderr.Trim()) 'devices-stderr'
    return Identity $r.stdout
}
function Probe($serial,$bytes){
    $data=@{}
    foreach($key in $fields){
        Require ((Device) -ceq $serial) 'device-change'
        $r=InvokeRead $key $serial
        $data[$key]=Field $key $r.stdout $r.stderr
    }
    Require ((Device) -ceq $serial) 'device-change'
    return CheckFields $data $bytes
}
function MustFail([scriptblock]$action,[string]$id){
    try{[void](& $action)}catch{if($_.Exception.Message -eq $id){return};throw}
    throw "negative control passed: $id"
}
if($SelfTest){
    $v=@{product='pineapple';'current-slot'='b';'is-userspace'='no';unlocked='yes';'max-download-size'='0x1000'}
    Require ((Identity "MOCK1`tfastboot`r`n") -ceq 'MOCK1') 'one-device'
    Require ((Identity '') -eq '') 'none'
    MustFail {Identity "A fastboot`nB fastboot"} 'ambiguous-device'
    MustFail {Identity 'A unauthorized'} 'ambiguous-device'
    foreach($k in $fields){
        $line="(bootloader) ${k}: $($v[$k])`r`nFinished. Total time: 0.001s"
        Require ((Field $k '' $line) -eq $v[$k]) 'stderr'
        Require ((Field $k $line '') -eq $v[$k]) 'stdout'
        MustFail {Field $k $line $line} 'missing-or-conflicting'
    }
    MustFail {Field 'product' '' 'FAILED'} 'query-error'
    MustFail {Field 'product' '' "product:`r`npineapple"} 'missing-or-conflicting'
    MustFail {Field 'product' 'product: pineapple' 'product:'} 'missing-or-conflicting'
    MustFail {Field 'product' 'product: pineapple' 'product: other'} 'missing-or-conflicting'
    MustFail {Identity "A fastboot`nB fastbootd"} 'ambiguous-device'
    MustFail {Field 'unlocked' '' ''} 'missing-or-conflicting'
    foreach($pair in @(@('product','other','product'),@('current-slot','a','slot'),@('is-userspace','yes','not-bootloader'),@('unlocked','no','locked-or-unknown'),@('max-download-size','-1','invalid-limit'))){
        $bad=$v.Clone();$bad[$pair[0]]=$pair[1];MustFail {CheckFields $bad 4096} $pair[2]
    }
    Require ((CheckFields $v 4096) -eq 4096) 'limit-hex'
    $v['max-download-size']='4096';Require ((CheckFields $v 4096) -eq 4096) 'limit-decimal'
    MustFail {CheckFields $v 4097} 'size'
    Require ((Transition 'A' '' 'present') -eq 'absent') 'disconnect'
    Require ((Transition 'A' 'A' 'absent') -eq 'reappeared') 'reconnect'
    MustFail {Transition 'A' 'B' 'absent'} 'different-device'
    MustFail {InvokeRead 'not-allowed' 'MOCK'} 'blocked-command'
    $tmp=[IO.Path]::GetTempFileName()
    try{
        [IO.File]::WriteAllBytes($tmp,[byte[]](97,98,99))
        Require ((FileCheck $tmp 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad') -eq 3) 'hash'
        MustFail {FileCheck $tmp ('0'*64)} 'hash-mismatch'
        [IO.File]::WriteAllText($tmp,'')
        Record $tmp 'mock' @{exitCode=0;stdout='one';stderr='two'}
        $r=Get-Content -LiteralPath $tmp -Raw | ConvertFrom-Json
        Require ($r.utc -and $r.stdout -eq 'one' -and $r.stderr -eq 'two') 'record'
    }finally{[IO.File]::Delete($tmp)}
    Write-Output 'PASS offline PowerShell: identity, fields, hash, limit, transitions, streams'
    return
}
Require ($env:OS -eq 'Windows_NT') 'Windows-only'
Require ($Fastboot -and $File -and $ExpectedSHA256) 'supply trusted tool, reference file and expected digest'
$exe=(Get-Item -LiteralPath $Fastboot).FullName
Require ([IO.Path]::GetFileName($exe) -ieq 'fastboot.exe') 'tool-name'
$dir=Join-Path $env:LOCALAPPDATA ('CaihongPrivate\'+[guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($dir)
$log=Join-Path $dir 'private.jsonl'
Write-Output "Private log (do not share): $dir"
try{
    $bytes=FileCheck $File $ExpectedSHA256
    $serial=Device
    Require ($serial.Length -gt 0) 'no-device'
    $cap=Probe $serial $bytes
    $state='present';$watch=[Diagnostics.Stopwatch]::StartNew()
    while($watch.Elapsed.TotalSeconds -lt $ObserveSeconds){
        Start-Sleep -Milliseconds 1000
        $next=Transition $serial (Device) $state
        if($next -ne $state){Record $log 'link' @{exitCode=0;stdout=$next;stderr=''}}
        if($next -eq 'reappeared'){$cap=Probe $serial $bytes}
        $state=$next
    }
    Require ($state -ne 'absent') 'not-reconnected'
    Require ((FileCheck $File $ExpectedSHA256) -eq $bytes) 'file-changed'
    Write-Output "READ ONLY PASS: pineapple slot b; limit=$cap file=$bytes. NOT boot clearance."
}catch{
    Record $log 'stop' @{exitCode=1;stdout='';stderr=$_.Exception.Message}
    throw 'STOP: incomplete or conflicting evidence. Review the private log locally.'
}
