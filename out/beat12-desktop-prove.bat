@echo off
setlocal
taskkill /F /IM anki.exe 2>nul
mkdir "%USERPROFILE%\Documents\GrokTutor\beat12-prove" 2>nul
del /Q "%USERPROFILE%\Documents\GrokTutor\beat12-prove\*" 2>nul
mkdir "%USERPROFILE%\Documents\GrokTutor\beat12-prove\export" 2>nul
set GROK_ANKI_BEAT12_AUTO=1
set GROK_ANKI_BEAT12_MODE=collection
set GROK_ANKI_BEAT12_DUMP=%USERPROFILE%\Documents\GrokTutor\beat12-prove\beat12-dump.txt
set GROK_ANKI_BEAT12_PROOF=%USERPROFILE%\Documents\GrokTutor\beat12-prove\beat12-dock-proof.png
set GROK_ANKI_BEAT12_GRAPH_DIR=%USERPROFILE%\Documents\GrokTutor\beat12-prove
set GROK_ANKI_BEAT12_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat12-prove\export
set GROK_ANKI_BEAT12_PROOF_DELAY_MS=8000
set ANKI=%LOCALAPPDATA%\Programs\Anki\anki.exe
if not exist "%ANKI%" set ANKI=C:\Program Files\Anki\anki.exe
echo ANKI=%ANKI%
echo AUTO=%GROK_ANKI_BEAT12_AUTO%
"%ANKI%"
echo EXIT=%ERRORLEVEL%
