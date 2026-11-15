@echo off
rem Lints capability.yaml with Polychro (schema + official Ikanos ruleset), then runs ikanos validate.
setlocal
cd /d "%~dp0.."
if not exist lint\ikanos-schema.json call "%~dp0get-lint-files.cmd" || exit /b 1
polychro lint --schema lint\ikanos-schema.json --ruleset lint\ikanos-rules.yml capability.yaml || exit /b 1
call ikanos validate capability.yaml
