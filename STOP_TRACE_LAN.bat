@echo off
cd /d "%~dp0"
call STOP_TRACE.bat
echo LAN mode stopped; localhost mode can be started with START_TRACE.bat
