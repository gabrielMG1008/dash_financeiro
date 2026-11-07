@echo off
rem ============================================
rem  Inicia o Dash Financeiro e abre no navegador
rem ============================================
cd /d C:\Users\gabri\Desktop\projetos\dash_financeiro

rem Liga o servidor numa janela minimizada (fechar essa janela desliga o dash)
start "Dash Financeiro" /min "C:\Users\gabri\AppData\Local\Programs\Python\Python314\python.exe" app.py --sem-debug

rem Espera o servidor responder (sem PowerShell, que e lento para abrir logo apos ligar o PC)
set /a tentativas=0
:espera
curl.exe -s -o nul --max-time 2 http://127.0.0.1:5000/
if not errorlevel 1 goto abrir
set /a tentativas+=1
if %tentativas% geq 120 goto abrir
ping -n 2 127.0.0.1 >nul
goto espera

:abrir
rem ============================================
rem  Musica aleatoria no YouTube (janela propria no Edge)
rem ============================================
setlocal enabledelayedexpansion
set n=0
for /f "usebackq delims=" %%L in ("%~dp0musicas.txt") do (
  set "linha=%%L"
  if not "!linha!"=="" if not "!linha:~0,1!"=="#" (
    set /a n+=1
    set "musica[!n!]=%%L"
  )
)

if !n! geq 1 (
  set /a sorteio=!random! %% !n! + 1
  for %%i in (!sorteio!) do start "" /min msedge --new-window "!musica[%%i]!"
  ping -n 4 127.0.0.1 >nul
)
endlocal

rem Dash por ultimo, para ficar na tela em foco
start "" msedge --new-window http://127.0.0.1:5000