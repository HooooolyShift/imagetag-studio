# Silently start Ollama (11434) and ComfyUI (8188) if they are not already listening.
# Created 2026-10-07. ASCII-only on purpose (PowerShell 5.1 reads non-BOM files as ANSI).
# 2026-10-09: SwarmUI (7801) autostart removed at user's request - the browser UI is no
#             longer used; the native DLC window only needs Ollama + ComfyUI.
# 2026-10-12: path updated to the Aki v3.2 pack (old v1.5 pack removed).
$comfy = 'E:\ComfyUI\ComfyUI-aki-v3.2\ComfyUI'
if (-not (Test-NetConnection -ComputerName 127.0.0.1 -Port 11434 -InformationLevel Quiet -WarningAction SilentlyContinue)) {
    if (Test-Path 'D:\LocalAI\start-ollama.cmd') {
        Start-Process -FilePath 'D:\LocalAI\start-ollama.cmd' -WindowStyle Hidden
    }
}
# 2026-10-12: ComfyUI autostart disabled at the user's request (it holds GPU memory all
#             day). Start it on demand instead: Aki launcher, or
#             "cd $comfy; .\python\python.exe main.py --port 8188 --listen 127.0.0.1".
# if (-not (Test-NetConnection -ComputerName 127.0.0.1 -Port 8188 -InformationLevel Quiet -WarningAction SilentlyContinue)) {
#     Start-Process -FilePath "$comfy\python\python.exe" `
#         -ArgumentList 'main.py','--listen','127.0.0.1','--port','8188' `
#         -WorkingDirectory $comfy -WindowStyle Hidden
# }
