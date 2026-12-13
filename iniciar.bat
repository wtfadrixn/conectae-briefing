@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
call :localizar_python
if defined RUN_PY goto menu

echo Python 3.10 ou superior nao encontrado.
echo Instalando Python 3.13 para o usuario atual...
where winget >nul 2>nul
if errorlevel 1 (
    echo O WinGet nao esta disponivel. Atualize o Instalador de Aplicativo pela Microsoft Store.
    goto falha
)
winget install --id Python.Python.3.13 --exact --source winget --scope user --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
set "INSTALL_RESULT=%errorlevel%"
call :localizar_python
if defined RUN_PY goto menu
echo Nao foi possivel localizar o Python apos a instalacao. Codigo do WinGet: %INSTALL_RESULT%.
echo Se o instalador pediu reinicio, reinicie o Windows e execute iniciar.bat de novo.
goto falha

:menu
echo Conectae Briefing
echo.
echo [1] Abrir a interface no navegador
echo [2] Ver demonstracao no terminal, sem chave
echo [3] Gerar briefing no terminal com a Groq
choice /c 123 /n /m "Escolha 1, 2 ou 3: "
if errorlevel 3 goto groq
if errorlevel 2 goto demo
goto interface

:interface
echo Abrindo a interface. Feche esta janela para encerrar.
%RUN_PY% web.py
goto fim

:demo
%RUN_PY% briefing.py --demo
goto fim

:groq
if not defined GROQ_API_KEY (
    echo Configure GROQ_API_KEY no ambiente antes de usar esta opcao.
    goto falha
)
if not defined GROQ_MODEL (
    echo Configure GROQ_MODEL no ambiente antes de usar esta opcao.
    goto falha
)
echo Edite exemplo.txt para testar com outro texto.
%RUN_PY% briefing.py exemplo.txt
if errorlevel 1 goto falha
goto fim

:fim
set "RESULTADO=%errorlevel%"
echo.
pause
exit /b %RESULTADO%

:falha
pause
exit /b 1

:localizar_python
set "RUN_PY="
if exist "%LocalAppData%\Programs\Python\Python313\python.exe" (
    "%LocalAppData%\Programs\Python\Python313\python.exe" -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
    if not errorlevel 1 set RUN_PY="%LocalAppData%\Programs\Python\Python313\python.exe"
)
if defined RUN_PY exit /b 0
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
    if not errorlevel 1 set "RUN_PY=py -3"
)
if defined RUN_PY exit /b 0
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /i /v /l /c:"\Microsoft\WindowsApps\"') do (
    "%%P" -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
    if not errorlevel 1 (
        set RUN_PY="%%P"
        exit /b 0
    )
)
exit /b 1
