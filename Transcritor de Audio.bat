@echo off
REM Abre o Transcritor de Audio usando o ambiente Python 3.11 (.venv_audio)
cd /d "%~dp0"
".venv_audio\Scripts\pythonw.exe" "audio_text.py"
