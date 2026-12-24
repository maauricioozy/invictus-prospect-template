# Prepara o projeto no Windows: ambiente do Python, dependências, navegador sem janela e o arquivo .env.
# Rode uma vez, no terminal aberto dentro da pasta do projeto:
#
#     powershell -ExecutionPolicy Bypass -File .\setup.ps1
#
# Este arquivo é salvo em UTF-8 com BOM. Sem essa marca, o PowerShell que vem no Windows
# lê os acentos errado e nem começa.

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

function Stop-Setup($motivo) {
    Write-Host ""
    Write-Host "[erro] $motivo" -ForegroundColor Red
    exit 1
}
function Invoke-Passo($nome, $programa, $partes) {
    Write-Host "[...] $nome"
    & $programa @partes
    if ($LASTEXITCODE -ne 0) { Stop-Setup "$nome não terminou. Veja a mensagem acima, resolva e rode de novo." }
}

# O Windows pode ter um "python" que só abre a loja: vale o primeiro que responder com a versão certa.
$python = $null
$achado = $null
foreach ($nome in "py", "python", "python3") {
    if (-not (Get-Command $nome -ErrorAction SilentlyContinue)) { continue }
    $versao = $null
    try { $versao = & $nome -c "import sys; print('%d.%d' % sys.version_info[:2])" } catch { }
    if ("$versao" -match '^\d+\.\d+$') {
        $achado = $versao
        if ([version]$versao -ge [version]"3.10") { $python = $nome; break }
    }
}
if (-not $python) {
    if ($achado) { Stop-Setup "Este projeto pede o Python 3.10 ou mais novo, e aqui está o $achado. Baixe em https://www.python.org/downloads/" }
    Stop-Setup "Não encontrei o Python. Baixe em https://www.python.org/downloads/ e, se o instalador mostrar a opção Add python.exe to PATH, marque. Depois feche este terminal e abra outro."
}
Write-Host "[ok] Python $versao"

$doProjeto = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $doProjeto)) { Invoke-Passo "Criando o ambiente do Python na pasta .venv" $python @("-m", "venv", "--clear", ".venv") }
Invoke-Passo "Atualizando o pip" $doProjeto @("-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--upgrade", "pip")
Invoke-Passo "Instalando as dependências" $doProjeto @("-m", "pip", "install", "--quiet", "-r", "requirements.txt")
Invoke-Passo "Baixando o navegador sem janela que confere os anúncios" $doProjeto @("-m", "playwright", "install", "--only-shell", "chromium")

if (Test-Path ".env") {
    Write-Host "[ok] O seu .env continua como estava"
} else {
    Copy-Item ".env.example" ".env"
    Write-Host "[ok] Arquivo .env criado"
}

Write-Host ""
Write-Host "Tudo pronto. Agora:" -ForegroundColor Green
Write-Host ""
Write-Host "  1. Abra o .env com  notepad .env"
Write-Host "     e preencha GOOGLE_PLACES_API_KEY, AGENCIA, SEGMENTO e CIDADE."
Write-Host "  2. Nesta mesma pasta, abra o Claude Code com  claude"
Write-Host "  3. Escreva para ele: Leia o PROMPT.md e siga as fases."
Write-Host ""
Write-Host "Para ver antes o CRM de exemplo, com empresas inventadas:"
Write-Host "  .venv\Scripts\python build_html_v2.py --demo"
Write-Host "  e abra o arquivo examples\index.html"
Write-Host ""
