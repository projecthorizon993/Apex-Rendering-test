$ErrorActionPreference='Stop'
$env:AGE_REPORT=(Resolve-Path reports).Path
$env:GALLIUM_DRIVER='llvmpipe'
$env:AGE_EEVEE_TRACE='1'
$env:AGE_EEVEE_VIEWPORT='0'
$env:OMP_NUM_THREADS='4'
$env:LP_NUM_THREADS='4'
$variants=if($env:PILOT -eq 'true'){@('age')}else{@('full','lite','age')}
$cases=if($env:PILOT -eq 'true'){@('control','age')}else{@('full','lite','control','age')}
$errorsFound=@()
$machine=$env:COMPUTERNAME
$cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name
"Runner $machine / $cpu / $env:ImageVersion" | Tee-Object -FilePath reports/machine.txt
function Invoke-Case([string]$variant,[string]$scene,[string]$key,[string]$script) {
    if ($env:COMPUTERNAME -ne $machine) { throw 'Unexpected host change' }
    $env:AGE_CASE=$key
    $env:AGE_VARIANT=$variant
    $bin=(Resolve-Path "bins/$variant/blender.exe").Path
    $blend=if($scene -eq 'night'){'night/akina_touge_night.blend'}else{'heavy/haruna.blend'}
    $log="reports/$key.log"
    $argsList=@('-b','--factory-startup','--disable-autoexec','--gpu-backend','opengl',$blend,'--python-exit-code','1','--python',"ci/$script.py")
    if($script -eq 'viewport'){
        $argsList=@('--window-geometry','0','0','800','600')+$argsList[1..($argsList.Count-1)]
    }
    Write-Host "$machine $key" 
    $proc=Start-Process -FilePath $bin -ArgumentList $argsList -PassThru -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError "reports/$key.err"
    if (!$proc.WaitForExit(900000)) { $proc.Kill(); throw "Timeout $key" }
    $proc.WaitForExit()
    Get-Content $log -Tail 10
    Get-Content "reports/$key.err" -Tail 6
    if ($proc.ExitCode -ne 0) {throw "$key exited $($proc.ExitCode)"}
    if($script -in 'render','viewport'){
        if(!(Test-Path "reports/$key.json")){throw "Missing $key output"}
        if(Select-String -Path $log,"reports/$key.err" -Pattern 'GPUShader.*Error|Shader Compilation failed|Error compiling|Traceback' -Quiet){throw "Shader error in $key"}
        if($key -like '*-age-viewport' -and !(Select-String -Path $log,"reports/$key.err" -SimpleMatch 'AGE viewport moving pixel size 2' -Quiet)){throw "Missing AGE viewport dispatch"}
        if($script -eq 'render' -and $key -like 'night-age-*' -and !(Select-String -Path $log,"reports/$key.err" -SimpleMatch 'AGE: HiZ volume dispatch enabled' -Quiet)){throw "Missing AGE depth dispatch"}
    } else {
        $source=if($scene -eq 'night'){'akina-report.json'}else{'haruna-report.json'}
        Move-Item -LiteralPath $source -Destination "reports/$key.json"
    }
}
foreach($scene in 'night','heavy'){
    foreach($case in $cases){
        if ($env:PILOT -eq 'true' -and $case -eq 'control') {continue}
        $variant=if($case -eq 'control'){'age'}else{$case}
        $env:AGE_EEVEE_VIEWPORT=if($case -eq 'age'){'1'}else{'0'}
        $env:AGE_EEVEE_DEPTH='0'
        try {Invoke-Case $variant $scene "$scene-$case-viewport" 'viewport'} catch {$errorsFound+=$_.Exception.Message; Write-Warning $_.Exception.Message}
    }
}
$env:AGE_EEVEE_VIEWPORT='0'
if ($env:PILOT -ne 'true'){
foreach($variant in $variants){
    foreach($scene in 'night','heavy'){
        $script=if($scene -eq 'night'){'validate'}else{'haruna'}
        try {Invoke-Case $variant $scene "$scene-$variant-host" $script} catch {$errorsFound+=$_.Exception.Message}
    }
}
foreach($scene in 'night','heavy'){
    $rounds=if($env:PILOT -eq 'true'){1}else{2}
    for($round=1;$round -le $rounds;$round++){
        $order=$cases.Clone()
        if($round -eq 2){[array]::Reverse($order)}
        foreach($case in $order){
            $variant=if($case -eq 'control'){'age'}else{$case}
            $env:AGE_EEVEE_DEPTH=if($case -eq 'age'){'1'}else{'0'}
            try {Invoke-Case $variant $scene "$scene-$case-$round" 'render'} catch {$errorsFound+=$_.Exception.Message}
        }
    }
}
}
if ($errorsFound.Count){$errorsFound | Tee-Object -FilePath reports/failures.txt;throw 'One or more checks failed'}
