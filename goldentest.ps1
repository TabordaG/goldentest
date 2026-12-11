# Atalho: roda o GoldenTest.
#   .\goldentest.ps1                      abre a interface
#   .\goldentest.ps1 comparar figma.png app.png --abrir
#   .\goldentest.ps1 lote pasta_com_pares
# Usa o Python de $env:GOLDENTEST_PYTHON, senão E:\GoldenTest_local\.venv, senão o "python" do PATH.
$py = $env:GOLDENTEST_PYTHON
if (-not $py) { $py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe" }
if (-not (Test-Path $py)) { $py = "E:\GoldenTest_local\.venv\Scripts\python.exe" }
if (-not (Test-Path $py)) { $py = "python" }
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONPATH = $PSScriptRoot
& $py -W ignore -m goldentest @args
exit $LASTEXITCODE
