param([string]$VC='C:/Program Files/Microsoft Visual Studio/2022/Professional/VC/Tools/MSVC/14.44.35207')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$oldTemp,$oldTmp=$env:TEMP,$env:TMP
Push-Location -LiteralPath $root
try {
$dir=New-Item -Force -ItemType Directory "$root/Saved/VFX03/Tests"
$env:TMP=$dir.FullName
$env:TEMP=$dir.FullName
python -B "$PSScriptRoot/check.py"
if($LASTEXITCODE){throw 'Offline audit failed'}
Set-Location -LiteralPath $dir.FullName
$sdk=(Get-ChildItem 'C:/Program Files (x86)/Windows Kits/10/Lib' -Directory | Sort-Object Name -Descending | Where-Object {Test-Path "$($_.FullName)/um/x64/kernel32.lib"} | Select-Object -First 1).FullName
$ucrt=$sdk.Replace("\Lib\","\Include\")
& "$VC/bin/Hostx64/x64/cl.exe" /nologo /std:c++17 /W4 /WX /EHsc /MT "/I$VC/include" "/I$ucrt/ucrt" "$PSScriptRoot/test.cpp" /link "/LIBPATH:$VC/lib/x64" "/LIBPATH:$sdk/um/x64" "/LIBPATH:$sdk/ucrt/x64"
if($LASTEXITCODE){throw 'Compilation failed'}
& "$dir/test.exe"
if($LASTEXITCODE){throw "Cue test failed at line $LASTEXITCODE"}
'VFX03 event checks passed'
} finally { Pop-Location; $env:TEMP,$env:TMP=$oldTemp,$oldTmp }
