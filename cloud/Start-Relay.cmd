@echo off
setlocal
cd /d "%~dp0"
where node.exe >nul 2>nul
if errorlevel 1 goto neednode
node.exe -e "if(Number(process.versions.node.split('.')[0])<24)process.exit(1)"
if errorlevel 1 goto neednode
where npm.cmd >nul 2>nul
if errorlevel 1 goto neednode
set "FAM_DEPLOY_TOOLS=%LOCALAPPDATA%\FAM\cloud-cli"
set "WRANGLER_SEND_METRICS=false"
node.exe -e "const path=require('node:path');const base=path.join(process.env.FAM_DEPLOY_TOOLS,'node_modules');try{if(require(path.join(base,'wrangler','package.json')).version==='4.174.0'&&require(path.join(base,'@napi-rs','keyring','package.json')).version==='1.3.0'&&require(path.join(base,'@napi-rs','keyring')).Entry)process.exit(0)}catch{}process.exit(1)"
if not errorlevel 1 goto launch
call npm.cmd install --prefix "%FAM_DEPLOY_TOOLS%" --no-fund --no-audit --no-save --no-package-lock wrangler@4.174.0 @napi-rs/keyring@1.3.0
if errorlevel 1 goto failed
:launch
if /i "%~1"=="--dry-run" (
 node.exe deploy.mjs --dry-run
 exit /b
)
node.exe deploy.mjs --desktop
if errorlevel 1 goto failed
pause
exit /b 0
:neednode
echo Install Node.js 24 LTS with npm from https://nodejs.org/ and run this again.
:failed
pause
exit /b 1
