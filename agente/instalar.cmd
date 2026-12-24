@echo off
title TagShip - Imprimir desde el celular
set "TS_FILE=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(Get-Content -LiteralPath $env:TS_FILE -Raw) -split '(?m)^#PS#\r?$',2; Invoke-Expression $s[1]"
echo.
pause
exit /b
#PS#
$ErrorActionPreference = 'Stop'
try {
  Write-Host ''
  Write-Host '  IMPRIMIR DESDE EL CELULAR' -ForegroundColor Cyan
  Write-Host '  Instalando...'
  Write-Host ''
  # La impresora: primero la del instalador de TagShip
  $todas = @(Get-Printer)
  $p = @($todas | Where-Object { $_.Name -eq 'TagShip 100x150' })
  if ($p.Count -eq 0) { $p = @($todas | Where-Object { $_.Name -match 'TagShip|Label|9X20|9X00|9280' -or $_.DriverName -match 'TagShip|Label|9X20|9X00|9280' }) }
  if ($p.Count -ne 1) {
    if ($todas.Count -eq 0) { throw 'No hay impresoras instaladas. Primero instalá la TagShip.' }
    $lista = if ($p.Count -gt 1) { $p } else { $todas }
    Write-Host '  ¿Cuál es tu TagShip?'
    for ($i = 0; $i -lt $lista.Count; $i++) { Write-Host ('    {0}. {1}' -f ($i + 1), $lista[$i].Name) }
    $n = 0
    if (-not [int]::TryParse((Read-Host '  Escribí el número y apretá Enter'), [ref]$n) -or $n -lt 1 -or $n -gt $lista.Count) { throw 'Ese número no está en la lista.' }
    $p = @($lista[$n - 1])
  }

  $carpeta  = Join-Path $env:LOCALAPPDATA 'TagShip'
  $programa = Join-Path $carpeta 'agente.ps1'
  $inicio   = Join-Path ([Environment]::GetFolderPath('Startup')) 'TagShip - Imprimir desde el celular.lnk'
  New-Item -ItemType Directory -Path $carpeta -Force | Out-Null
  # Si ya estaba instalado, cerrar el anterior
  Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -like "*$programa*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  [IO.File]::WriteAllBytes($programa, [Convert]::FromBase64String('@@PROGRAMA@@'))
  $json = @{ servidor = '@@SERVIDOR@@'; clave = '@@CLAVE@@'; impresora = $p[0].Name; inicio = $inicio } | ConvertTo-Json
  [IO.File]::WriteAllText((Join-Path $carpeta 'config.json'), $json, (New-Object Text.UTF8Encoding $true))

  # Que arranque solo con la compu
  $argumentos = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$programa`""
  $acceso = (New-Object -ComObject WScript.Shell).CreateShortcut($inicio)
  $acceso.TargetPath = Join-Path $PSHOME 'powershell.exe'
  $acceso.Arguments = $argumentos
  $acceso.WindowStyle = 7
  $acceso.Save()
  Start-Process -FilePath $acceso.TargetPath -ArgumentList $argumentos -WindowStyle Hidden

  Write-Host '  ¡LISTO!' -ForegroundColor Green
  Write-Host ('  Impresora: ' + $p[0].Name)
  Write-Host ''
  Write-Host '  Desde el celular, entrá a TagStudio y tocá "Mandar a imprimir".'
  Write-Host '  La etiqueta sale sola, mientras la compu esté prendida.'
} catch {
  Write-Host ('  No se pudo instalar: ' + $_.Exception.Message) -ForegroundColor Red
}
