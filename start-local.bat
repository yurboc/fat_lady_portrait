@echo off
chcp 65001 >nul
cd /d "%~dp0"
docker info >nul 2>&1
if errorlevel 1 ( echo Запусти Docker Desktop и повтори. & pause & exit /b 1 )
echo Собираю (первый раз 3-6 минут)...
docker compose -f docker-compose.local.yml up -d --build
if errorlevel 1 ( echo Ошибка сборки, смотри вывод выше. & pause & exit /b 1 )
echo Жду готовности...
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 90;$i++){ try{ if((Invoke-WebRequest -UseBasicParsing http://localhost:8080/api/health -TimeoutSec 2).StatusCode -eq 200){ $ok=$true; break } }catch{}; Start-Sleep -Seconds 2 }; if($ok){exit 0}else{exit 1}"
if errorlevel 1 ( echo Не поднялось за 3 минуты: docker compose -f docker-compose.local.yml logs -f app & pause & exit /b 1 )
start "" http://localhost:8080/
timeout /t 2 /nobreak >nul
start "" http://localhost:8080/operator
