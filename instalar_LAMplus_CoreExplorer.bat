@echo off
setlocal EnableExtensions
rem ======================================================================
rem  LAM+ Core Explorer - installer for Windows (double-click this file)
rem  Same steps as LAM+ Core QC: a .venv in this folder, the packages of
rem  requirements.txt, and a desktop shortcut made by setup_shortcut.py.
rem  Needs Python 3.11 to 3.13 (python.org) and internet during the install.
rem ======================================================================
title LAM+ Core Explorer - installer
cd /d "%~dp0"

echo.
echo  LAM+ Core Explorer - installation
echo  Folder: %CD%
echo.

rem --- the app runs from this folder: it must not be a temporary copy of a zip
set "HERE=%CD%"
if /i not "%HERE:\AppData\Local\Temp\=%"=="%HERE%" goto :tempfolder

rem --- find Python 3.11-3.13 (Streamlit 1.68 needs 3.11 or newer) (py launcher first, then python on the PATH)
set "PY="
for %%V in (3.12 3.13 3.11) do (
    if not defined PY (
        py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V"
    )
)
if not defined PY (
    python -c "import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>nul && set "PY=python"
)
if not defined PY goto :nopython
echo  [1/4] Python found: %PY%

rem --- an installation of an earlier version? ask, then replace it in its own folder
set "TARGETFILE=%TEMP%\lamplus_ce_target_%RANDOM%.txt"
%PY% install_update.py --target-file "%TARGETFILE%"
if errorlevel 2 goto :cancelled
if errorlevel 1 goto :failed
set "TARGET="
set /p TARGET=<"%TARGETFILE%"
del "%TARGETFILE%" >nul 2>nul
if not defined TARGET goto :failed
rem (no parenthesised blocks around paths: a folder name with ")" would break them)
if /i "%TARGET%"=="%HERE%" goto :installhere
cd /d "%TARGET%"
if errorlevel 1 goto :failed
echo  Installing in / Instalando em: "%TARGET%"
:installhere

rem --- 1. virtual environment
if exist ".venv\Scripts\python.exe" (
    echo  [2/4] The .venv already exists: it is updated.
) else (
    echo  [2/4] Creating the virtual environment .venv ...
    %PY% -m venv .venv
    if errorlevel 1 goto :failed
)

rem --- 2. packages
echo  [3/4] Installing the packages (a few minutes the first time) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip --disable-pip-version-check -q
".venv\Scripts\python.exe" -m pip install -r requirements.txt --disable-pip-version-check
if errorlevel 1 goto :failed

rem --- 3. icon and desktop shortcut
echo  [4/4] Creating the desktop shortcut ...
".venv\Scripts\python.exe" setup_shortcut.py
if errorlevel 1 goto :failed

echo.
echo  ==================================================================
echo   Done. Open "LAM+ Core Explorer" from the desktop icon.
echo   Pronto. Abra o "LAM+ Core Explorer" pelo icone da area de trabalho.
echo   Keep this folder where it is: the icon starts the app from here.
echo   Nao mova esta pasta: o icone abre o app a partir dela.
echo      "%CD%"
if /i "%CD%"=="%HERE%" goto :donemsg
echo.
echo   The earlier version was replaced in its own folder. The folder you
echo   extracted can now be deleted. / A versao anterior foi substituida na
echo   pasta dela. A pasta que voce extraiu pode ser apagada:
echo      "%HERE%"
:donemsg
echo  ==================================================================
echo.
pause
exit /b 0

:cancelled
echo.
echo  Installation cancelled: the installed version was kept.
echo  Instalacao cancelada: a versao instalada foi mantida.
echo.
pause
exit /b 1

:tempfolder
echo  This folder is a temporary copy (the zip was opened, not extracted).
echo  Extract the zip first (right click, "Extract All..."), to a folder that
echo  will stay, e.g. Documents\LAMplus-Core-Explorer, and run this file there.
echo.
echo  Esta pasta e uma copia temporaria (o zip foi aberto, nao extraido).
echo  Extraia o zip (botao direito, "Extrair tudo...") numa pasta definitiva,
echo  ex.: Documentos\LAMplus-Core-Explorer, e rode este arquivo de la.
echo.
pause
exit /b 1

:nopython
echo  Python 3.11 to 3.13 was not found on this computer.
echo  1. Download it from https://www.python.org/downloads/windows/
echo     (for example Python 3.12, "Windows installer (64-bit)").
echo  2. In the first screen of its installer tick "Add python.exe to PATH".
echo  3. Run this file again.
echo.
echo  O Python 3.11 a 3.13 nao foi encontrado neste computador.
echo  1. Baixe em https://www.python.org/downloads/windows/ (ex.: Python 3.12).
echo  2. Na primeira tela do instalador marque "Add python.exe to PATH".
echo  3. Rode este arquivo de novo.
echo.
pause
exit /b 1

:failed
echo.
echo  The installation stopped with an error (see the lines above).
echo  Check the internet connection and run this file again.
echo  A instalacao parou com um erro (veja as linhas acima).
echo  Confira a internet e rode este arquivo de novo.
echo.
pause
exit /b 1
