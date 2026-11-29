@echo off
chcp 65001 >nul
cd /d "%~dp0"
:menu
echo.
echo ===== Smart Home IoT - chay nhanh =====
echo  1. Chay gateway (tu tim hub, mo trang http://localhost:5000)
echo  2. Nap lai firmware cho hub voi Wi-Fi cua noi nay (can cap USB)
echo  3. Test giong noi tren mic cua hub
echo  4. Thoat
echo.
set /p c=Chon 1-4: 
if "%c%"=="1" powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_gateway.ps1
if "%c%"=="2" powershell -NoProfile -ExecutionPolicy Bypass -File scripts\flash_hub.ps1
if "%c%"=="3" powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_voice_test.ps1
if "%c%"=="4" exit /b
goto menu