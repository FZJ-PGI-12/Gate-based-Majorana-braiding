@echo off
setlocal
cd /d "%~dp0"

echo [1/2] create conda environment...
call conda env create --file environment_windows.yml
if errorlevel 1 goto :error

echo [2/2] install pip packages...
call conda run --no-capture-output -n gate-based-majorana-braiding python -m pip install --no-deps -r requirements-pip.txt
if errorlevel 1 goto :error

echo finished.
echo activate env with: conda activate gate-based-majorana-braiding
exit /b 0

:error
echo installation failed.
exit /b 1
