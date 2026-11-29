@echo off
chcp 65001 >nul
title Popote - robot de prix
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo.
  echo Node.js nest pas installe sur cet ordinateur.
  echo Installe la version LTS depuis https://nodejs.org puis relance ce fichier.
  echo.
  pause
  exit /b 1
)
if not exist node_modules\playwright (
  echo Premiere utilisation : installation du robot, 1 a 2 minutes...
  set PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
  call npm install --no-audit --no-fund
)
set POPOTE_LOCAL=1
echo.
echo Le robot va ouvrir Microsoft Edge. Ne ferme pas les fenetres : il les fermera lui-meme.
echo Duree prevue : 25 a 30 minutes.
echo.
node collecter.mjs
echo.
echo Termine. Le bilan est aussi enregistre dans data\meta.json
pause
