@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "APP=%~dp0src"
set "FOLLOWLENS_WAIT="
if exist "%APP%\__main__.py" goto python
echo.
echo   Os arquivos do FollowLens nao estao ao lado deste atalho.
echo   Extraia o ZIP inteiro: botao direito no ZIP, "Extrair tudo", e abra o
echo   FollowLens.bat da pasta extraida.
if not defined CI pause
exit /b 1

:python
set "PYTHON="
set "TEST=import sys; sys.exit(sys.version_info < (3, 10))"
py -3 -I -c "%TEST%" >nul 2>&1 && set "PYTHON=py -3"
if not defined PYTHON python -I -c "%TEST%" >nul 2>&1 && set "PYTHON=python"
if defined PYTHON goto run
echo.
echo   O FollowLens precisa do Python 3.10 ou mais recente.
echo   Baixe em https://www.python.org/downloads/ e abra este atalho de novo.
if not defined CI pause
exit /b 1

:run
set "FIRST=%~1"
if not defined FIRST goto menu
if "%FIRST:~0,1%"=="-" goto options
if not "%~2"=="" if exist "%~2" goto many
if not "%~2"=="" goto options

rem Um ZIP solto sobre o atalho: abre o relatorio, e a janela espera se algo der errado.
set "FOLLOWLENS_WAIT=1"
%PYTHON% -I -B -X utf8 "%APP%" --abrir -- "%~f1"
goto end

:many
echo.
echo   Solte um arquivo de cada vez.
echo   Se o Instagram mandou mais de um ZIP, extraia todos para a mesma pasta e
echo   escolha a opcao 2 do menu.
if not defined CI pause
exit /b 2

:options
%PYTHON% -I -B -X utf8 "%APP%" %*
exit /b %ERRORLEVEL%

:menu
%PYTHON% -I -B -X utf8 "%APP%"

:end
set "STATUS=%ERRORLEVEL%"
if "%STATUS%"=="1" if not defined CI pause
exit /b %STATUS%
