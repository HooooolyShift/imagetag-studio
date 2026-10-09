# Silently start Ollama (11434) and ComfyUI (8188) if they are not already listening.
# Created 2026-10-07. ASCII-only on purpose (PowerShell 5.1 reads non-BOM files as ANSI).
# 2026-10-09: SwarmUI (7801) autostart removed at user's request - the browser UI is no
#             longer used; the native DLC window only needs Ollama + ComfyUI.
$comfy = 'E:\ComfyUI\ComfyUI-aki-v1.5\ComfyUI-aki-v1.5'
if (-not (Test-NetConnection -ComputerName 127.0.0.1 -Port 11434 -InformationLevel Quiet -WarningAction SilentlyContinue)) {
    if (Test-Path 'D:\LocalAI\start-ollama.cmd') {
        Start-Process -FilePath 'D:\LocalAI\start-ollama.cmd' -WindowStyle Hidden
    }
}
if (-not (Test-NetConnection -ComputerName 127.0.0.1 -Port 8188 -InformationLevel Quiet -WarningAction SilentlyContinue)) {
    Start-Process -FilePath "$comfy\python\python.exe" `
        -ArgumentList 'main.py','--listen','127.0.0.1','--port','8188' `
        -WorkingDirectory $comfy -WindowStyle Hidden
}
