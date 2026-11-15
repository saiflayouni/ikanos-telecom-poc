@echo off
rem Downloads the Ikanos 1.0.0-beta8 JSON Schema and Polychro ruleset into lint\
rem (Apache-2.0, from https://github.com/naftiko/ikanos at tag v1.0.0-beta8).
setlocal
cd /d "%~dp0.."
set BASE=https://raw.githubusercontent.com/naftiko/ikanos/v1.0.0-beta8/modules/ikanos-spec/src/main/resources
if not exist lint mkdir lint
curl.exe -fsSL -o lint\ikanos-schema.json %BASE%/schemas/ikanos-schema.json || exit /b 1
curl.exe -fsSL -o lint\ikanos-rules.yml %BASE%/rules/ikanos-rules.yml || exit /b 1
echo Downloaded lint\ikanos-schema.json and lint\ikanos-rules.yml
