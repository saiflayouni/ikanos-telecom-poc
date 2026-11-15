@echo off
rem Calls the MCP server with curl: tools/list, then get-subscriber-profile for SUB-1001, SUB-1002 and SUB-9999.
rem The bearer token is read from secrets.yaml (key: mcp-server-token).
setlocal
cd /d "%~dp0.."
if not exist secrets.yaml (
  echo secrets.yaml not found. Run: copy secrets.example.yaml secrets.yaml
  exit /b 1
)
set TOKEN=
for /f "tokens=1,* delims=:" %%a in ('findstr /b "mcp-server-token" secrets.yaml') do set TOKEN=%%b
if not defined TOKEN (
  echo mcp-server-token not found in secrets.yaml
  exit /b 1
)
set TOKEN=%TOKEN: =%
set TOKEN=%TOKEN:"=%
set URL=http://localhost:3001/mcp
set H=-H "Content-Type: application/json" -H "Authorization: Bearer %TOKEN%" -H "MCP-Protocol-Version: 2026-07-28"

echo --- tools/list
curl.exe -s %URL% %H% -H "Mcp-Method: tools/list" --data @requests\tools-list.json
echo.
echo --- get-subscriber-profile SUB-1001
curl.exe -s %URL% %H% -H "Mcp-Method: tools/call" -H "Mcp-Name: get-subscriber-profile" --data @requests\get-profile-SUB-1001.json
echo.
echo --- get-subscriber-profile SUB-1002
curl.exe -s %URL% %H% -H "Mcp-Method: tools/call" -H "Mcp-Name: get-subscriber-profile" --data @requests\get-profile-SUB-1002.json
echo.
echo --- get-subscriber-profile SUB-9999 (expected: isError true)
curl.exe -s %URL% %H% -H "Mcp-Method: tools/call" -H "Mcp-Name: get-subscriber-profile" --data @requests\get-profile-unknown.json
echo.
