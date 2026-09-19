@echo off
setlocal
taskkill /F /IM anki.exe 2>nul
mkdir "%USERPROFILE%\Documents\GrokTutor\beat11-prove" 2>nul
del /Q "%USERPROFILE%\Documents\GrokTutor\beat11-prove\*" 2>nul
mkdir "%USERPROFILE%\Documents\GrokTutor\beat11-prove\export" 2>nul
set GROK_ANKI_BEAT11_AUTO=1
set GROK_ANKI_BEAT11_MODE=collection
set GROK_ANKI_BEAT11_DUMP=%USERPROFILE%\Documents\GrokTutor\beat11-prove\beat11-dump.txt
set GROK_ANKI_BEAT11_PROOF=%USERPROFILE%\Documents\GrokTutor\beat11-prove\beat11-dock-proof.png
set GROK_ANKI_BEAT11_WEB_DUMP=%USERPROFILE%\Documents\GrokTutor\beat11-prove\beat11-web-dump.txt
set GROK_ANKI_BEAT11_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat11-prove\export
set GROK_ANKI_BEAT11_PROOF_DELAY_MS=8000
set ANKI=%LOCALAPPDATA%\Programs\Anki\anki.exe
if not exist "%ANKI%" set ANKI=C:\Program Files\Anki\anki.exe
echo ANKI=%ANKI%
echo AUTO=%GROK_ANKI_BEAT11_AUTO%
"%ANKI%"
echo EXIT=%ERRORLEVEL%
