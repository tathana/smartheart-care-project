@echo off
echo [SmartHeart] Connecting to device via ADB...
"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe" reverse tcp:8000 tcp:8000
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Failed to reverse port. 
    echo Please make sure:
    echo 1. Your phone is connected to the PC via USB cable.
    echo 2. USB Debugging is turned ON in Developer Options on your phone.
) else (
    echo.
    echo [SUCCESS] Port 8000 has been forwarded successfully!
    echo.
    echo You can now set:
    echo   static const _Env _env = _Env.usb;
    echo in 'lib/core/api/endpoints.dart' and the app will connect to localhost (your PC).
)
echo.
pause
