# Cria o venv dedicado do MotionScribe e instala as dependencias.
# RNF-02: venv sempre dentro do repo, nunca instalacao global.
# Uso: .\setup_venv.ps1

$ErrorActionPreference = "Stop"

$venvName = if ($env:MOTIONSCRIBE_VENV_NAME) { $env:MOTIONSCRIBE_VENV_NAME } else { ".venv-motionscribe" }

if (-not (Test-Path $venvName)) {
    python -m venv $venvName
}

& "$venvName\Scripts\python.exe" -m pip install --upgrade pip
& "$venvName\Scripts\python.exe" -m pip install -r requirements.txt

Write-Host "Venv pronto. Ative com: $venvName\Scripts\activate"
