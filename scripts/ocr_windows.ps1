param(
    [Parameter(Mandatory=$true)][string]$Imagen,
    [Parameter(Mandatory=$true)][string]$Salida
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]

$taskAsTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
function Esperar-Operacion($Operacion, [Type]$Tipo) {
    $taskAwait = $taskAsTask.MakeGenericMethod($Tipo).Invoke($null, @($Operacion))
    $taskAwait.Wait()
    return $taskAwait.Result
}
$taskImagePath = (Resolve-Path -LiteralPath $Imagen).Path
$taskFile = Esperar-Operacion ([Windows.Storage.StorageFile]::GetFileFromPathAsync($taskImagePath)) ([Windows.Storage.StorageFile])
$taskStream = Esperar-Operacion ($taskFile.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
try {
    $taskDecoder = Esperar-Operacion ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($taskStream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $taskBitmap = Esperar-Operacion ($taskDecoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    try {
        $taskEngine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
        if ($null -eq $taskEngine) { throw 'No hay un idioma OCR disponible.' }
        $taskOcr = Esperar-Operacion ($taskEngine.RecognizeAsync($taskBitmap)) ([Windows.Media.Ocr.OcrResult])
        $taskResult = @{
            idioma_motor = $taskEngine.RecognizerLanguage.LanguageTag
            imagen = $taskImagePath
            lineas = @($taskOcr.Lines | ForEach-Object { $_.Text })
            estado = 'candidato_ocr_requiere_revision_visual'
        }
        $taskOutput = [System.IO.Path]::GetFullPath($Salida)
        $taskProject = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..')) + [System.IO.Path]::DirectorySeparatorChar
        if (-not $taskOutput.StartsWith($taskProject, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw 'El resultado OCR debe guardarse dentro del proyecto.'
        }
        [System.IO.File]::WriteAllText($taskOutput, ($taskResult | ConvertTo-Json -Depth 6), [System.Text.UTF8Encoding]::new($false))
    } finally { $taskBitmap.Dispose() }
} finally { $taskStream.Dispose() }
