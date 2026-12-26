@echo off
chcp 65001 >nul
REM Пульт ведущего: открывается сразу, пароль вводить не нужно (ключ внутри ссылки).
set "URL=https://194-87-126-144.sslip.io/panel?key=nw5dmrvgtupea4uv7ci4n0zt"
set "CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
if exist "%CHROME%" (
  start "" "%CHROME%" --app="%URL%" --user-data-dir="%TEMP%\fat-lady-operator" ^
    --no-first-run --no-default-browser-check --window-size=1200,900
) else (
  start "" "%URL%"
)
