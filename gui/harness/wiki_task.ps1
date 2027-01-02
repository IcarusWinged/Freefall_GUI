# Divefall harness on real Windows: Divefall GUI + buddy, Chrome on Wikipedia, the Freefall Windows
# client driving it with Gemini, the whole desktop recorded by ffmpeg (gdigrab).
param([string]$Out = "out", [string]$Model = "gemini-3.5-flash-lite", [int]$Limit = 230)
$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force -Path "$Out\frames" | Out-Null
$Out = (Resolve-Path $Out).Path
$task = "In the browser you see Wikipedia. Use the Wikipedia search box to search for Claude, click the Search button next to the box (do not press Enter), and open the article about Claude, the AI assistant made by Anthropic. Then scroll down once to show the article."

# 1. record the desktop for a fixed time (ffmpeg then finalizes the file by itself)
$ff = Start-Process ffmpeg -ArgumentList "-y -loglevel error -f gdigrab -framerate 10 -i desktop -t $Limit -c:v libx264 -preset veryfast -pix_fmt yuv420p `"$Out\recording.mp4`"" -PassThru -RedirectStandardError "$Out\ffmpeg.log"

# 2. the app under control
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
Start-Process $chrome -ArgumentList "--force-renderer-accessibility","--no-first-run","--new-window","--window-position=380,0","--window-size=900,700","https://en.wikipedia.org/wiki/Main_Page"
Start-Sleep 10

# 3. the real Freefall brain on Gemini
Start-Process python -ArgumentList "-m freefall serve --host 127.0.0.1 --port 8765 --provider gemini:$Model" -RedirectStandardOutput "$Out\brain.log" -RedirectStandardError "$Out\brain.err.log" -WindowStyle Hidden
for ($i = 0; $i -lt 60; $i++) { try { (New-Object Net.Sockets.TcpClient("127.0.0.1", 8765)).Close(); break } catch { Start-Sleep 1 } }
divefall check 8765 --mode background | Tee-Object "$Out\divefall-check.json"

# 4. the Divefall GUI and buddy; requests from the buddy run through the Freefall Windows client
$client = (Resolve-Path "clients\target\release\freefall-windows.exe").Path
Start-Process python -ArgumentList "-m divefall_gui connect 8765 --mode background --private chrome --hands `"$client`" --accept-hosted --qt pyside6" -RedirectStandardOutput "$Out\divefall.log" -RedirectStandardError "$Out\divefall.err.log"
Start-Sleep 6
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -Namespace W -Name M -MemberDefinition '[DllImport("user32.dll")] public static extern void mouse_event(int f,int x,int y,int d,int e);'
function MoveMouse($x,$y){ [System.Windows.Forms.Cursor]::Position = New-Object System.Drawing.Point($x,$y) }
foreach ($xy in @(@(200,200),@(600,300),@(900,450),@(400,600),@(700,200),@(300,400))) { MoveMouse $xy[0] $xy[1]; Start-Sleep -Milliseconds 600 }

# 5. ask from the buddy: park the pointer, land on the buddy (it trails the pointer), click it, type, Enter
MoveMouse 700 420; Start-Sleep 3
MoveMouse 727 450; Start-Sleep -Milliseconds 700
[W.M]::mouse_event(2,0,0,0,0); Start-Sleep -Milliseconds 80; [W.M]::mouse_event(4,0,0,0,0)
Start-Sleep 2
[System.Windows.Forms.SendKeys]::SendWait($task)
Start-Sleep 1
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
# let the agent work (the Windows client ends on its own; the GUI prints its lines)
Start-Sleep -Seconds ([Math]::Max(10, $Limit - 75))
"asked from the buddy" | Tee-Object "$Out\result.txt"

# 6. finish the recording, cut frames
$ff.WaitForExit(($Limit + 30) * 1000) | Out-Null
ffmpeg -y -loglevel error -i "$Out\recording.mp4" -vf "fps=1,scale=960:-1" "$Out\frames\f%03d.png"
$n = (Get-ChildItem "$Out\frames").Count
"frames: $n" | Tee-Object -Append "$Out\result.txt"
