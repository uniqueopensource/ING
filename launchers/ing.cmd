@echo off
setlocal
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0ing.pyz" %*
exit /b %errorlevel%
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0ing.pyz" %*
exit /b %errorlevel%
:missing
echo ING requires Python 3.10 or newer. 1>&2
exit /b 2
