@echo off
setlocal
taskkill /F /IM anki.exe 2>nul
mkdir "%USERPROFILE%\Documents\GrokTutor\beat13-prove" 2>nul
del /Q "%USERPROFILE%\Documents\GrokTutor\beat13-prove\*" 2>nul
mkdir "%USERPROFILE%\Documents\GrokTutor\beat13-prove\export" 2>nul
set GROK_ANKI_BEAT13_AUTO=1
set GROK_ANKI_BEAT13_MODE=collection
set GROK_ANKI_BEAT13_DUMP=%USERPROFILE%\Documents\GrokTutor\beat13-prove\beat13-dump.txt
set GROK_ANKI_BEAT13_PROOF=%USERPROFILE%\Documents\GrokTutor\beat13-prove\beat13-dock-proof.png
set GROK_ANKI_BEAT13_GRAPH_DIR=%USERPROFILE%\Documents\GrokTutor\beat13-prove
set GROK_ANKI_BEAT13_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat13-prove\export
set GROK_ANKI_BEAT13_PROOF_DELAY_MS=8000
set ANKI=%LOCALAPPDATA%\Programs\Anki\anki.exe
if not exist "%ANKI%" set ANKI=C:\Program Files\Anki\anki.exe
echo ANKI=%ANKI%
echo AUTO=%GROK_ANKI_BEAT13_AUTO%
"%ANKI%"
echo EXIT=%ERRORLEVEL%
