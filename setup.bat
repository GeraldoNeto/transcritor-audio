@echo off
REM ============================================================
REM  Instalador do Transcritor de Audio
REM  Cria o ambiente Python 3.11 e instala as dependencias.
REM  Rode UMA vez antes de usar o "Transcritor de Audio.bat".
REM ============================================================
cd /d "%~dp0"

echo.
echo === Criando ambiente Python 3.11 (.venv_audio) ===
py -3.11 -m venv .venv_audio
if errorlevel 1 (
    echo.
    echo ERRO: Python 3.11 nao encontrado.
    echo Instale o Python 3.11 em https://www.python.org/downloads/
    echo e marque "Add to PATH" durante a instalacao.
    pause
    exit /b 1
)

echo.
echo === Instalando dependencias (whisperx, torch, python-docx) ===
echo Isso baixa cerca de 2 GB e pode demorar na primeira vez...
".venv_audio\Scripts\python.exe" -m pip install --upgrade pip
".venv_audio\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ERRO ao instalar as dependencias. Verifique sua conexao e tente de novo.
    pause
    exit /b 1
)

echo.
echo === Tudo pronto! ===
echo Lembre-se de instalar o FFmpeg (uma vez):  winget install Gyan.FFmpeg
echo Depois, use o "Transcritor de Audio.bat" para abrir o programa.
echo.
pause
