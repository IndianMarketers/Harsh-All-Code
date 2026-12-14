@echo off
rem -------------------------------------------------
rem run_first_row.bat – process only the first row of input.csv
rem -------------------------------------------------

rem 1️⃣ Launch Chrome (or Brave) with remote‑debugging on port 9222
rem If Chrome is on your PATH:
start "" "chrome.exe" --remote-debugging-port=9222
rem If you prefer Brave, replace the above line with:
rem start "" "brave.exe" --remote-debugging-port=9222

rem 2️⃣ Wait a few seconds for the browser to initialise
timeout /t 5 >nul

rem 3️⃣ Run the Ahrefs UR extractor on the first CSV row (Website mode)
echo 1 | python ahrefs_ur_extractor.py --limit 1

rem End of script
