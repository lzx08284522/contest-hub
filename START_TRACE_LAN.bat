@echo off
setlocal
cd /d "%~dp0"
for /f "tokens=2 delims=:" %%A in ('ipconfig ^| findstr /R /C:"IPv4 Address" /C:"IPv4 位址"') do set "TRACE_LAN_IP=%%A"
set "TRACE_LAN_IP=%TRACE_LAN_IP: =%"
if "%TRACE_LAN_IP%"=="" set "TRACE_LAN_IP=192.168.1.112"
echo Trace LAN URL: http://%TRACE_LAN_IP%:8000/
set "TRACE_LAN_IP=%TRACE_LAN_IP%"
call START_TRACE.bat --lan --no-browser
