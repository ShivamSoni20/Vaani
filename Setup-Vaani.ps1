[CmdletBinding()]
param([switch]$Download)

$ErrorActionPreference = 'Stop'
$missing = 0
function Report-Missing([string]$Message) {
    $script:missing++
    Write-Output "MISSING $Message"
}
function Confirm-Asset($Name, $Bytes, $Source) {
    Write-Host "$Name ($Bytes bytes) from $Source"
    return ((Read-Host 'Download this item? Type YES') -ceq 'YES')
}
function Test-Asset($Path, $Size, $Hash) {
    if (!(Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    if ((Get-Item -LiteralPath $Path).Length -ne $Size) { return $false }
    return (!$Hash -or (Get-FileHash -LiteralPath $Path).Hash -eq $Hash)
}
function Receive-Asset($Path, $Size, $Source, $Hash) {
    if (Test-Path -LiteralPath $Path) { throw "Inspect existing incorrect file first: $Path" }
    $temp = "$Path.$([guid]::NewGuid()).part"
    New-Item -ItemType Directory -Force -Path (Split-Path $Path) | Out-Null
    curl.exe --fail --location --proto '=https' --max-filesize $Size --output $temp $Source
    if ($LASTEXITCODE -or !(Test-Asset $temp $Size $Hash)) { throw "Check failed: $temp" }
    Move-Item -LiteralPath $temp -Destination $Path
}

if (!$Download) { Write-Output 'Check only. No downloads.' }
$python = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
if (!(Test-Path $python)) { $python = 'python.exe' }
$uv = 'uv.exe'
if (!(Get-Command $uv -ErrorAction SilentlyContinue)) {
    $uv = Join-Path $PSScriptRoot 'backend\.venv\Scripts\uv.exe'
}
$env:COREPACK_ENABLE_NETWORK = '0'
$env:npm_config_offline = 'true'
foreach ($command in @($python,$uv,'node.exe','pnpm.cmd')) {
    if (!(Get-Command $command -ErrorAction SilentlyContinue)) {
        Report-Missing "$command (install manually)"
        continue
    }
    $version = & $command --version
    if ($LASTEXITCODE -or ($command -eq $python -and $version -notmatch '^Python 3\.1[23]\.')) {
        Report-Missing "$command (requires Python 3.12 or 3.13 for backend)"
    } else { Write-Output "$(Split-Path $command -Leaf) $version" }
}
$env:OLLAMA_HOST = '127.0.0.1:11434'
$installer = Join-Path $PSScriptRoot 'models\installers\OllamaSetup.exe'
$url = 'https://github.com/ollama/ollama/releases/download/v0.40.24/OllamaSetup.exe'
if (!(Get-Command ollama.exe -ErrorAction SilentlyContinue)) {
    if ($Download -and !(Test-Path $installer) -and (Confirm-Asset $installer 2080988552 $url)) {
        Receive-Asset $installer 2080988552 $url $null
    }
    Report-Missing "Ollama. Install manually from $installer (2080988552 bytes). Check qwen3:4b afterwards."
} else {
    Write-Output 'Ollama CLI present'
    $listing = ollama.exe list
    $digest = '359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7'
    if (!$LASTEXITCODE -and $Download -and !($listing -match '^qwen3:4b\s') -and
        (Confirm-Asset 'qwen3:4b' 2497293931 'https://ollama.com/library/qwen3:4b (mutable tag, local server storage)')) {
        ollama.exe pull qwen3:4b
        $listing = ollama.exe list
    }
    try {
        $tags = Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 5
        $model = $tags.models | Where-Object name -EQ 'qwen3:4b'
    } catch { $model = $null }
    if (($listing -match '^qwen3:4b\s') -and $model.digest -eq $digest -and $model.size -eq 2497293931) {
        Write-Output 'qwen3:4b listed, digest and 2497293931 bytes verified'
    } else { Report-Missing 'Matching qwen3:4b (2497293931 bytes) in local Ollama. Serve models\ollama first.' }
}

$bge = Join-Path $PSScriptRoot 'models\bge-m3'
$base = 'https://huggingface.co/BAAI/bge-m3/resolve/5617a9f61b028005a4858fdac845db406aefb181'
$sizes = @{
    'config.json'=687
    'config_sentence_transformers.json'=123
    'modules.json'=349
    'sentence_bert_config.json'=54
    'sentencepiece.bpe.model'=5069051
    'sparse_linear.pt'=3516
    'special_tokens_map.json'=964
    'tokenizer_config.json'=444
    'tokenizer.json'=17098108
    '1_Pooling/config.json'=191
    'pytorch_model.bin'=2271145830
}
$bad = 0
foreach ($name in $sizes.Keys) {
    $path = Join-Path $bge $name
    $hash = if ($name -eq 'pytorch_model.bin') { 'B5E0CE3470ABF5EF3831AA1BD5553B486803E83251590AB7FF35A117CF6AAD38' }
    if (Test-Asset $path $sizes[$name] $hash) { continue }
    if ($Download -and (Confirm-Asset $path $sizes[$name] "$base/$name")) {
        Receive-Asset $path $sizes[$name] "$base/$name" $hash
    } else {
        $bad++
        Report-Missing "$path ($($sizes[$name]) bytes, BGE-M3 total 2293319317 bytes)"
    }
}
if (!$bad) { Write-Output 'BGE-M3 verified 11 files, 2293319317 bytes, weight SHA-256 matched' }

$voice = Join-Path $PSScriptRoot 'backend\app\voice_assets.py'
if (Get-Command $python -ErrorAction SilentlyContinue) {
    $report = & $python -B $voice 2>&1
    if ($LASTEXITCODE -and $Download -and (Confirm-Asset 'Optional speech bundle' 274610140 'huggingface.co/Systran/faster-whisper-base and huggingface.co/rhasspy/piper-voices')) {
        & $python -B $voice --install
        $report = & $python -B $voice 2>&1
    }
    if ($LASTEXITCODE) {
        Write-Output 'Optional voice incomplete (274610140 bytes in models\faster-whisper-base and models\piper)'
        $report
    } else { Write-Output 'Optional voice verified 8 files, 274610140 bytes' }
} else { Write-Output 'Optional voice unchecked. Python required for models\faster-whisper-base and models\piper (274610140 bytes).' }
if ($missing) { throw "$missing required check(s) failed. Follow README.md." }
