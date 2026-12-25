@echo off
chcp 65001 >nul
set URL=http://localhost:8080/
set CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist %CHROME% set CHROME="C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
%CHROME% --kiosk --app=%URL% --autoplay-policy=no-user-gesture-required --user-data-dir=%TEMP%\fat-lady-kiosk --no-first-run --no-default-browser-check
