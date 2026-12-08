$ErrorActionPreference = 'Stop'
$toolRoot = 'C:\Users\Juanpa\Documents\GBATOPSP\tools'
$bash = Join-Path $toolRoot 'msys64\usr\bin\bash.exe'
if (!(Test-Path -LiteralPath $bash)) { throw "No se encuentra MSYS2: $bash" }
$platform = (Join-Path $PSScriptRoot 'platform').Replace('\','/').Replace('C:', '/c')
$command = 'export PSPDEV=/pspdev; export PATH=/usr/bin:/pspdev/bin:$PATH; make -C "' + $platform + '" PSPSDK=/pspdev/psp/sdk PSPDEV=/pspdev -j2'
& $bash -lc $command
if ($LASTEXITCODE -ne 0) { throw 'Fallo al compilar el prototipo PSP' }
$destination = Join-Path $PSScriptRoot 'dist\PSP\GAME\MKDS_CONTROLS_TEST'
New-Item -ItemType Directory -Force -Path $destination | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'platform\EBOOT.PBP') -Destination $destination
Write-Output "Prueba de controles (NO es el juego): $destination"
