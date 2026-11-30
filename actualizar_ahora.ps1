# actualizar_ahora.ps1
#
# Regenera el calendario desde la FPV y lo publica en GitHub, todo de una vez.
# Sirve como respaldo manual para los dias en que GitHub Actions falla porque
# la FPV bloquea la IP del servidor (error 403).
#
# Uso:
#     .\actualizar_ahora.ps1
#
# Para que se ejecute solo todos los dias desde tu propia IP (tu red domestica
# no esta bloqueada), registra una tarea programada con esto (PowerShell):
#
#     Register-ScheduledTask -TaskName "Voley Alianza" `
#       -Trigger (New-JobTrigger -Daily -At 07:00) `
#       -Action (New-ScheduledTaskAction -Execute "powershell.exe" `
#         -Argument "-ExecutionPolicy Bypass -NoProfile -File `"$PSScriptRoot\actualizar_ahora.ps1`"") `
#       -Description "Actualiza el calendario de Alianza Lima desde la FPV"
#
# Si PowerShell se queja de permisos, crea la tarea con la interfaz del
# Programador de tareas: accion "Iniciar un programa" -> powershell.exe con los
# argumentos de arriba.

$ErrorActionPreference = "Continue"
Set-Location -LiteralPath $PSScriptRoot

function Paso($t) { Write-Host "`n> $t" -ForegroundColor Cyan }
function Ok($t)   { Write-Host "  [OK] $t" -ForegroundColor Green }
function Mal($t)  { Write-Host "  [ERROR] $t" -ForegroundColor Red }

# --- python ------------------------------------------------------------------
$python = $null
foreach ($candidato in @("python", "py", "python3")) {
    $cmd = Get-Command $candidato -ErrorAction SilentlyContinue
    if ($cmd) { $python = $cmd.Source; break }
}
if (-not $python) {
    Mal "No encuentro python en el PATH."
    exit 1
}

# --- 1. regenerar el .ics desde la FPV --------------------------------------
Paso "Consultando la FPV y regenerando el calendario"
& $python "sync.py" "ics"
if ($LASTEXITCODE -ne 0) {
    Mal "La FPV no respondio, o bloqueo esta IP."
    Mal "El calendario publicado NO se toco (sigue con la ultima version buena)."
    exit 1
}

# --- 2. publicar (commit + merge con el robot + push) -----------------------
Paso "Publicando en GitHub"
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "publicar_en_github.ps1")
exit $LASTEXITCODE
