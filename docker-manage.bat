@echo off
REM Watermark Bot Docker Management Script for Windows

setlocal enabledelayedexpansion

set "command=%1"

if "%command%"=="" goto help
if "%command%"=="help" goto help
if "%command%"=="-h" goto help
if "%command%"=="--help" goto help

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not running. Please start Docker and try again.
    exit /b 1
)

if "%command%"=="build" goto build
if "%command%"=="start" goto start
if "%command%"=="stop" goto stop
if "%command%"=="restart" goto restart
if "%command%"=="logs" goto logs
if "%command%"=="status" goto status
if "%command%"=="update" goto update
if "%command%"=="clean" goto clean

echo [ERROR] Unknown command: %command%
goto help

:check_env
if not exist ".env" (
    echo [WARNING] .env file not found. Creating from template...
    copy .env.example .env >nul
    echo [WARNING] Please edit .env file with your Discord bot token and channel ID
    exit /b 1
)
exit /b 0

:build
echo [INFO] Building Watermark Bot Docker image...
docker build -t watermark-bot:latest .
if errorlevel 1 (
    echo [ERROR] Failed to build Docker image
    exit /b 1
)
echo [SUCCESS] Docker image built successfully!
goto end

:start
echo [INFO] Starting Watermark Bot...
call :check_env
if errorlevel 1 (
    echo [ERROR] Please configure .env file before starting the bot
    exit /b 1
)

docker-compose up -d
if errorlevel 1 (
    echo [ERROR] Failed to start the bot
    exit /b 1
)
echo [SUCCESS] Watermark Bot started successfully!
echo [INFO] Use 'docker-manage.bat logs' to view logs
goto end

:stop
echo [INFO] Stopping Watermark Bot...
docker-compose down
echo [SUCCESS] Watermark Bot stopped successfully!
goto end

:restart
echo [INFO] Restarting Watermark Bot...
call :stop
call :start
goto end

:logs
echo [INFO] Showing Watermark Bot logs (Ctrl+C to exit)...
docker-compose logs -f watermark-bot
goto end

:status
echo [INFO] Watermark Bot status:
docker-compose ps
goto end

:update
echo [INFO] Updating Watermark Bot...
call :stop
call :build
call :start
echo [SUCCESS] Watermark Bot updated successfully!
goto end

:clean
echo [WARNING] This will remove all Watermark Bot containers and images!
set /p confirm="Are you sure? (y/N): "
if /i "!confirm!"=="y" (
    echo [INFO] Cleaning up...
    docker-compose down --rmi all --volumes --remove-orphans
    echo [SUCCESS] Cleanup completed!
) else (
    echo [INFO] Cleanup cancelled
)
goto end

:help
echo Watermark Bot Docker Management Script
echo.
echo Usage: %0 [COMMAND]
echo.
echo Commands:
echo   build      Build the Docker image
echo   start      Start the bot (docker-compose up -d)
echo   stop       Stop the bot (docker-compose down)
echo   restart    Restart the bot
echo   logs       Show and follow logs
echo   status     Show container status
echo   update     Rebuild and restart the bot
echo   clean      Remove all containers and images
echo   help       Show this help message
echo.
echo Examples:
echo   %0 start
echo   %0 logs
echo   %0 restart

:end
endlocal
