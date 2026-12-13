@echo off
pushd "%~dp0" || exit /b 1
echo Open the URL shown below on this PC.
echo For phone access on the same Wi-Fi, replace 0.0.0.0 with this PC's IPv4 address.
python "%~dp0run.py" --lan
set "SERVER_EXIT=%ERRORLEVEL%"
popd
pause
exit /b %SERVER_EXIT%
