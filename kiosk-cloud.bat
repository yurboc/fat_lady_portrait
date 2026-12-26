@echo off
chcp 65001 >nul
REM Киоск на весь экран: портрет толстой дамы, без адресной строки и вкладок.
set "URL=https://194-87-126-144.sslip.io/"
set "CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
if exist "%CHROME%" (
  start "" "%CHROME%" --kiosk --app="%URL%" --autoplay-policy=no-user-gesture-required ^
    --user-data-dir="%TEMP%\fat-lady-kiosk" --no-first-run --no-default-browser-check ^
    --disable-features=Translate,TranslateUI --disable-pinch --overscroll-history-navigation=0
) else (
  start "" "%URL%"
)
