# TagShip: imprime solo lo que llega a la cola de TagStudio.
# Queda en segundo plano y arranca con la compu. Se quita desde TagStudio, en Cola de impresión.
param([switch]$UnaVez)
$ErrorActionPreference = 'Stop'
$carpeta = $PSScriptRoot
$config  = Get-Content -LiteralPath (Join-Path $carpeta 'config.json') -Raw | ConvertFrom-Json
$impresos = Join-Path $carpeta 'impresos.txt'
$registro = Join-Path $carpeta 'registro.txt'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

function Anotar([string]$texto) {
  if ((Test-Path -LiteralPath $registro) -and (Get-Item -LiteralPath $registro).Length -gt 200KB) { Remove-Item -LiteralPath $registro }
  Add-Content -LiteralPath $registro -Value ("{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $texto) -Encoding UTF8
}

if (-not ('TagShipRaw' -as [type])) {
Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class TagShipRaw {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
  public class DocInfo { public string Name; public string Output; public string DataType; }
  [DllImport("winspool.drv", CharSet = CharSet.Unicode, SetLastError = true)]
  static extern bool OpenPrinter(string name, out IntPtr h, IntPtr defaults);
  [DllImport("winspool.drv", SetLastError = true)]
  static extern bool ClosePrinter(IntPtr h);
  [DllImport("winspool.drv", CharSet = CharSet.Unicode, SetLastError = true)]
  static extern int StartDocPrinter(IntPtr h, int level, [In] DocInfo info);
  [DllImport("winspool.drv", SetLastError = true)]
  static extern bool EndDocPrinter(IntPtr h);
  [DllImport("winspool.drv", SetLastError = true)]
  static extern bool StartPagePrinter(IntPtr h);
  [DllImport("winspool.drv", SetLastError = true)]
  static extern bool EndPagePrinter(IntPtr h);
  [DllImport("winspool.drv", SetLastError = true)]
  static extern bool WritePrinter(IntPtr h, byte[] data, int count, out int written);
  static void Check(bool ok) { if (!ok) throw new Win32Exception(Marshal.GetLastWin32Error()); }
  public static void Send(string printer, byte[] data) {
    IntPtr h;
    Check(OpenPrinter(printer, out h, IntPtr.Zero));
    try {
      var info = new DocInfo { Name = "TagStudio", DataType = "RAW" };
      Check(StartDocPrinter(h, 1, info) != 0);
      try {
        Check(StartPagePrinter(h));
        int written;
        Check(WritePrinter(h, data, data.Length, out written));
        if (written != data.Length) throw new Exception("Windows no acepto todos los datos.");
        Check(EndPagePrinter(h));
      } finally { EndDocPrinter(h); }
    } finally { ClosePrinter(h); }
  }
}
'@
}

function Imprimir([byte[]]$datos) {
  if ($config.archivo) { [IO.File]::WriteAllBytes($config.archivo, $datos) }   # solo para pruebas
  else { [TagShipRaw]::Send($config.impresora, $datos) }
}

function Pedir([string]$metodo, [string]$ruta, [string]$json) {
  $r = [Net.HttpWebRequest]::Create($config.servidor + $ruta)
  $r.Method = $metodo; $r.Timeout = 60000; $r.ReadWriteTimeout = 60000
  $r.Headers['Authorization'] = 'Bearer ' + $config.clave
  if ($json) {
    $b = [Text.Encoding]::UTF8.GetBytes($json)
    $r.ContentType = 'application/json'; $r.ContentLength = $b.Length
    $s = $r.GetRequestStream(); $s.Write($b, 0, $b.Length); $s.Close()
  }
  $resp = $r.GetResponse()
  try {
    $m = New-Object IO.MemoryStream
    $resp.GetResponseStream().CopyTo($m)
    return @{ Estado = [int]$resp.StatusCode; Trabajo = $resp.Headers['X-Trabajo']; Datos = $m.ToArray() }
  } finally { $resp.Close() }
}

function Descomprimir([byte[]]$datos) {
  $entrada = New-Object IO.MemoryStream (,$datos)
  $gz = New-Object IO.Compression.GZipStream ($entrada, [IO.Compression.CompressionMode]::Decompress)
  $salida = New-Object IO.MemoryStream
  $gz.CopyTo($salida); $gz.Close()
  return ,$salida.ToArray()
}

# Una sola copia a la vez
$nuevo = $false
$unico = New-Object Threading.Mutex ($true, 'TagShipImpresionAutomatica', [ref]$nuevo)
if (-not $nuevo) { exit }

$espera = 4
while ($true) {
  try {
    $t = Pedir 'GET' '/api/agente/trabajo'
    $espera = 4
    if ($t.Estado -eq 200 -and $t.Trabajo) {
      # Si ya salió pero no se pudo avisar (se cortó internet), no se vuelve a imprimir
      $yaSalio = (Test-Path -LiteralPath $impresos) -and (@(Get-Content -LiteralPath $impresos) -contains $t.Trabajo)
      if (-not $yaSalio) {
        Imprimir (Descomprimir $t.Datos)
        $ultimos = @(if (Test-Path -LiteralPath $impresos) { Get-Content -LiteralPath $impresos -Tail 200 }) + $t.Trabajo
        Set-Content -LiteralPath $impresos -Value $ultimos -Encoding ASCII
        Anotar "Impreso $($t.Trabajo)"
      }
      [void](Pedir 'POST' '/api/agente/listo' (@{ id = $t.Trabajo } | ConvertTo-Json -Compress))
      $espera = 0
    }
  } catch {
    $error1 = $_.Exception
    while ($error1.InnerException -and -not ($error1 -is [Net.WebException])) { $error1 = $error1.InnerException }
    if ($error1 -is [Net.WebException] -and $error1.Response -and [int]$error1.Response.StatusCode -eq 401) {
      Anotar 'Esta compu se desconectó desde TagStudio.'
      if ($config.inicio) { Remove-Item -LiteralPath $config.inicio -ErrorAction SilentlyContinue }
      exit
    }
    Anotar ('Error: ' + $error1.Message)
    $espera = [Math]::Min(60, [Math]::Max(8, $espera * 2))
  }
  if ($UnaVez) { exit }
  Start-Sleep -Seconds $espera
}
