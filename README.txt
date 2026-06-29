VJ-P1RAT3
==========

Windows downloader for SoundCloud and Spotify links.

START
-----
1. Extract the ZIP.
2. Double-click "START VJ-P1RAT3.bat".
3. Choose an output directory.
4. Select or confirm the detected browser profile.
5. Open that browser and log into SoundCloud.
6. Wait until SoundCloud is fully loaded.
7. Close the browser completely, including background processes.
8. Return to VJ-P1RAT3 and press Enter to test the cookies.
9. Paste a SoundCloud or Spotify link.

COOKIE SETUP
------------
VJ-P1RAT3 reads the selected browser cookies once during setup and exports them
to a local cookie file:

vj_p1rat3_cookies.txt

You need to close the browser only for this export step. Immediately after
the export succeeds, VJ-P1RAT3 explicitly tells you that the browser can be
opened again. You may then leave it open while downloading.

Downloads use the exported cookie file instead of reading Opera GX's live
cookie database, which avoids errors such as:

Could not copy Chrome cookie database

Delete vj_p1rat3_cookies.txt to force a fresh cookie export.

OUTPUT
------
Both SoundCloud and Spotify downloads are saved directly into the same
directory selected by the user. No separate service subfolders are created.

CONFIGURATION
-------------
The program creates this internal folder beside the script:

VJ-P1RAT3 Data

It stores:
- vj_p1rat3_config.json
- vj_p1rat3_cookies.txt
- .vj_p1rat3_soundcloud_archive.txt
- .vj_p1rat3_spotify_archive.spotdl

Delete the config file to repeat first-run setup.

DEPENDENCIES
------------
The program checks installed versions of:
- yt-dlp
- spotDL
- FFmpeg

yt-dlp and spotDL are installed only when missing.
FFmpeg is installed through Winget only when missing.

SPOTIFY
-------
spotDL does not extract Spotify's encrypted stream. It uses Spotify metadata
and finds a matching recording through supported external providers.

Only download audio you own or have permission to save.

NEXT LAUNCHES
-------------
After the first successful setup, VJ-P1RAT3 jumps directly to the download
prompt. It only returns to setup automatically when a dependency, configuration
item, browser profile, output folder, or exported cookie file is missing.

At the link prompt, type:

xxx

to manually reopen setup and choose a new output directory, browser profile,
or export fresh cookies.


SPOTIFY FILE NAMES
------------------
Spotify downloads use spotDL's native output variables:

{list-position} - {artists} - {title}.{output-ext}

The program removes malformed placeholder files created by older VJ-P1RAT3
builds that used the unsupported {list-position:02d} formatter.


SPOTIFY ARCHIVE FIX
-------------------
Spotify archive tracking has been removed because a failed spotDL attempt could
still write the Spotify URL into the archive and cause future attempts to skip
the track. Older .vj_p1rat3_spotify_archive.spotdl files are deleted
automatically.


PROGRAM DATA FOLDER
-------------------
VJ-P1RAT3 keeps all internal files inside:

VJ-P1RAT3 Data

This folder is created beside VJ-P1RAT3.py and contains configuration, exported
cookies, and archive files. Download folders therefore contain audio only.

DOWNLOAD LOOP
-------------
After each download, the program returns directly to the link prompt. It no
longer asks whether you want to download another file. Press Enter on an empty
link field to exit.


SOUNDCLOUD ARCHIVE LOCATION
---------------------------
The active archive is always:

VJ-P1RAT3 Data\.vj_p1rat3_soundcloud_archive.txt

On launch, VJ-P1RAT3 creates this file if missing. If an older build left an
archive in the selected download folder, the program merges its entries into
the program-data archive and removes the old copy.


PROGRESS DISPLAY
----------------
SoundCloud downloads no longer print the full Python and yt-dlp command.
VJ-P1RAT3 replaces it with a live red, white, and grey progress bar. Relevant
warnings and errors are still shown when a download fails.


MULTI-BROWSER COOKIE SUPPORT
----------------------------
Browser setup now detects all available profiles rather than only "Default".

Supported detection includes:
- Opera GX and Opera
- Google Chrome: Default and Profile N
- Chrome Beta, Dev, and Canary
- Microsoft Edge: Default and Profile N
- Brave: Default and Profile N
- Vivaldi: Default and Profile N
- Chromium: Default and Profile N
- Firefox: every detected profile

For Chromium-family browsers, VJ-P1RAT3 tries both the standard profile name
and the absolute profile path. Select the exact profile in which SoundCloud is
logged in, then close all processes belonging to that browser before export.


CHROME / EDGE COOKIE FALLBACK
-----------------------------
Recent Chrome, Edge, Brave, Vivaldi, and Chromium builds on Windows may use
App-Bound/v20 cookie encryption that yt-dlp cannot reliably decrypt.

If automatic extraction fails, VJ-P1RAT3 now offers to import a Netscape-format
cookies.txt file. Export SoundCloud cookies from the browser, then paste the
full path to that file when prompted. The program validates that the file
contains SoundCloud cookies and copies it into VJ-P1RAT3 Data.

The browser does not need to be closed for manual cookie-file export/import.


FRIENDLY CHROME / EDGE FLOW
---------------------------
For Chrome, Edge, Brave, Vivaldi, and Chromium, VJ-P1RAT3 no longer wastes time
trying unreliable Windows cookie decryption.

Instead it:
1. Shows a short guided export process.
2. Can open yt-dlp's official cookie instructions.
3. Searches Downloads and Desktop for the newest valid SoundCloud cookies.txt.
4. Asks to use the detected file.
5. Opens a normal Windows file picker if no valid file is detected.
6. Copies the selected cookie file into VJ-P1RAT3 Data.

Opera GX, standard Opera, and Firefox continue using automatic cookie export.


NUMBERED BROWSER SELECTION
--------------------------
Detected browser profiles are displayed as a numbered list.

Enter the number of the browser profile you want to use. The program no longer
asks Y/N for each browser one by one. The final numbered option allows manual
entry when the required browser profile is not detected.


EDGE CRASH FIX
--------------
The numbered browser-menu revision accidentally removed the manual Chromium
cookie-import functions. Selecting Edge or Chrome therefore called an undefined
function and closed the program.

Those functions are restored. A global error screen was also added so an
unexpected error remains visible instead of immediately closing the window.


PYTHON STARTUP CHECK
--------------------
The Windows launcher checks for a working Python 3 installation before starting
VJ-P1RAT3. It tries "py -3" first, then "python". If neither works, it shows a
clear installation message instead of closing immediately.

CLEANER CONSOLE FLOW
--------------------
The console clears between major stages such as dependency checks, output
folder setup, browser selection, cookie setup, SoundCloud/Spotify downloads,
and the return to the main download prompt.


DESIGN TWEAKS
-------------
The download screen no longer shows the output path or the empty-field exit
instruction. In the setup hint, only "xxx" is displayed in red.


SOUNDCLOUD OUTPUT CLEANUP
-------------------------
The SoundCloud archive path is no longer displayed during downloads.

After a successful download, VJ-P1RAT3 keeps only:
- the final 100% progress bar;
- the saved-file confirmation.

The duplicate final progress bar and "SoundCloud job completed" message were
removed.


BROWSER EXTENSION COOKIE FLOW
-----------------------------
Chrome, Edge, Brave, Vivaldi, Chromium, and Firefox skip the close-browser
instructions and use an extension-based cookies.txt export flow.

Chrome-compatible browsers can open:
Get cookies.txt LOCALLY

Firefox receives Firefox-specific Netscape cookies.txt export instructions.

After export, VJ-P1RAT3 searches Downloads for the newest valid SoundCloud
cookies.txt and otherwise opens a Windows file picker.


ASCII HEADER
------------
The original three-line title was replaced with the ASCII artwork supplied in
123.txt. The SoundCloud archive-path status message was also removed.


EMPTY LINK BEHAVIOR
-------------------
Pressing Enter on an empty link field no longer exits VJ-P1RAT3. The program
stays open and returns to the link prompt.


DOWNLOAD QUEUE
--------------
Downloads now run in a background worker. While one track or playlist is being
processed, paste additional SoundCloud or Spotify links into the link prompt.
They are added to a first-in, first-out queue.

Typing xxx is temporarily blocked while downloads are active or queued, because
changing setup during an active job could corrupt paths or cookie state.

UNIFIED DOWNLOAD DESIGN
-----------------------
SoundCloud and Spotify now use the same red/white/grey progress bar and saved
file status format.


QUEUE DASHBOARD FIX
-------------------
Each queued link now has a persistent progress row. The active row displays the
current song title and live percentage. Queued rows stay visible at 0%, and
completed rows remain at 100% with the saved file path.

The input field now uses nonblocking Windows console input, so pasted links stay
in the correct prompt while the dashboard redraws.

Progress parsing reads both carriage-return and newline updates, restoring
spotDL's live intermediate progress instead of jumping directly from 0% to 100%.


FLICKER FIX
-----------
The live queue dashboard no longer calls cls on every refresh. It redraws in
place with ANSI cursor positioning and only repaints when the visible content
changes. The refresh interval was also reduced to four checks per second.


QUEUE DISPLAY CLEANUP
---------------------
The dashboard no longer displays saved-file paths.

It also no longer prints messages when a link is added to the queue. Queued
items use the neutral label "Waiting for track info" until the downloader
reports the actual track title, preventing long URLs from disrupting the queue
layout.


LINK ECHO FIX
-------------
Windows console echo is disabled while the live dashboard is active, so pasted
links are not left behind in the terminal. The input line is cleared
immediately after Enter, and URL-looking text is never used as a queue title.


STATUS LABEL FIX
----------------
Queue status labels now use a fixed six-character width. This prevents DONE
from leaving trailing characters from ACTIVE, such as DONEVE.


CTYPES STARTUP FIX
------------------
Added the missing ctypes import required by the Windows console echo controls.


GLOBAL CTYPES IMPORT FIX
------------------------
ctypes is now imported at module scope before all Windows console-control
functions. The previous function-local import was removed.


HIDDEN LINK INPUT AND TITLE FIX
-------------------------------
Pasted and typed links are no longer rendered anywhere in the live dashboard.
The prompt remains visible, but its contents stay hidden.

Queued jobs now begin with a stable service label such as SoundCloud track,
Spotify track, Spotify album, or Spotify playlist. The label is replaced by
detected metadata or the final downloaded filename when available.

Archived SoundCloud tracks are also recognised by their yt-dlp archive message.


CLIPBOARD PASTE FIX
-------------------
Ctrl+V now reads Unicode text directly from the Windows clipboard. The pasted
URL remains hidden, but the prompt displays [link ready] to confirm that the
link was captured. Press Enter to add it to the queue.

Only the first non-empty clipboard line is accepted.


VISIBLE PASTE FIX
-----------------
The actual typed or pasted link is visible in the prompt before submission.
Pressing Enter clears it immediately before the link is processed.

Ctrl+V now uses 64-bit-safe Windows clipboard API signatures and retries if the
clipboard is temporarily locked. A hidden Tk clipboard reader is used as a
fallback.


SOUNDCLOUD DOWNLOAD RESTORED
----------------------------
The title-tracking --print option caused yt-dlp to enter simulation mode.
SoundCloud commands now explicitly include --no-simulate, so audio is downloaded
normally while title and progress tracking remain enabled.

Missing-cookie and archive failures are now shown directly in the queue row.


SOUNDCLOUD PIPELINE REBUILD
---------------------------
Removed all yt-dlp --print hooks from SoundCloud downloads.

Live title and percentage data now use yt-dlp's dedicated --progress-template
output. The final MP3 filename is used as the definitive queue title.

Single tracks are no longer blocked by the persistent playlist archive. The
archive is used only for SoundCloud /sets/ playlist URLs.

The command ignores external yt-dlp configuration files and explicitly disables
simulation. If a cookie-based public-track download fails, VJ-P1RAT3 retries
once without cookies.


SPOTIFY FILENAME FIX
--------------------
Spotify files now use:
Artist - Title.mp3

The empty list-position placeholder was removed, so single tracks no longer
begin with an unwanted " - " prefix.

SETUP SCREEN ISOLATION
----------------------
Typing xxx now suspends the live dashboard before setup opens, restores normal
console input, and clears the screen. Old completed download rows cannot redraw
over setup.

After setup, the idle download worker is restarted so updated output-folder and
cookie settings are used by future downloads.


VISUAL DASHBOARD CLEANUP
------------------------
The pasted-link preview is limited to one terminal row and uses an ellipsis
when it exceeds the available width.

Every dashboard row is cleared before being rewritten. Wrapped URLs, duplicate
headers, old queue rows, and partial status text cannot remain on screen.

Routine background downloader messages are suppressed while the dashboard owns
the console. Warnings and errors use the dashboard status area instead.


COLLECTION FOLDERS
------------------
Collection links now create their own folders:

- SoundCloud /sets/ links:
  Downloads/<set title>/<track files>

- Spotify playlist links:
  Downloads/<playlist name>/<track files>

- Spotify album links:
  Downloads/<album name>/<track files>

Single-track links continue saving directly into the selected download folder.

Audio-file detection now scans recursively, so completion detection and final
track-title updates work for files inside collection folders.
