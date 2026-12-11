@echo off
node "%~dp0serve.cjs"
if errorlevel 1 pause
