# Uso (de qualquer pasta): .\instalador\build.ps1
$ErrorActionPreference = "Stop"
$raiz = Split-Path $PSScriptRoot -Parent
Set-Location $raiz
$py = ".venv\Scripts\python.exe"

function Executar($exe, $argumentos) {
    & $exe @argumentos
    if ($LASTEXITCODE -ne 0) { throw "Falhou: $exe (código $LASTEXITCODE)" }
}

Executar $py @("-m", "pytest", "-q")
Executar $py @("-m", "PyInstaller", "instalador\toolbox.spec", "--noconfirm")

if (-not (Test-Path "instalador\tesseract\tesseract.exe")) {
    Write-Warning "Tesseract ausente: o instalador será gerado SEM OCR. Veja instalador\README.md."
}

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "ISCC.exe não encontrado. Instale o Inno Setup 6." }

$versao = & $py -c "import toolbox; print(toolbox.__version__)"
if ($LASTEXITCODE -ne 0 -or -not $versao) { throw "Não foi possível ler a versão do pacote." }
Executar $iscc @("/DVersao=$versao", "instalador\setup.iss")
Write-Host "Pronto: Output\ToolboxFiscal-Setup.exe"
