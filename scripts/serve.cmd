@echo off
rem Serves the capability on http://localhost:3001 (MCP). Stop with Ctrl+C.
setlocal
cd /d "%~dp0.."
if not exist secrets.yaml (
  echo secrets.yaml not found. Run: copy secrets.example.yaml secrets.yaml
  exit /b 1
)
call ikanos serve capability.yaml
