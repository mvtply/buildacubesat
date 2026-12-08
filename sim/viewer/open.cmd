@echo off
rem SPDX-License-Identifier: Apache-2.0
rem Serves this folder at http://127.0.0.1:8765 and opens the browser. Cesium does not draw the globe when the page is opened straight from disk.
cd /d "%~dp0"
start "" cmd /c "timeout /t 2 >nul & start http://127.0.0.1:8765/index.html"
py -3.11 -m http.server 8765 --bind 127.0.0.1
