@echo off
rem ============================================
rem  Inicia o Dash Financeiro e abre no navegador
rem ============================================
cd /d C:\Users\gabri\Desktop\projetos\dash_financeiro

rem Liga o servidor numa janela minimizada (fechar essa janela desliga o dash)
start "Dash Financeiro" /min "C:\Users\gabri\AppData\Local\Programs\Python\Python314\python.exe" app.py --sem-debug

rem Espera o servidor responder (ate ~60s) e so entao abre o navegador
powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){ try{ Invoke-WebRequest -Uri http://127.0.0.1:5000 -UseBasicParsing -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep -Seconds 1 } }; Start-Process 'http://127.0.0.1:5000'"