# Game-Account-Manager
GAME ACCOUNT MANAGER with WINDOWS / GUI LAUNCHER 

WINDOWS / GUI LAUNCHER (OPTIONAL INSTALL)

1. Extract the complete ZIP into any writable folder you intend to keep.

2. Install Python 3.10 or newer with Tkinter (included in standard Windows
   Python installation), if not already installed.

3. Double-click Open-Launcher.cmd or Game-Manager-Launcher.pyw.

4. Choose your preferred mode:

   PORTABLE: Click Open manager to start the hidden local server and browser.
   No installation, startup entry, or administration permissions needed.
   Closing the launcher leaves the server running; reopen it to stop it.

   INSTALLED: Click Install on startup to register this folder's launcher
   for automatic server startup when you sign in to Windows. This optional
   action starts the server immediately and does not open a browser at login.
   Keep the folder in the same location until you uninstall.
   Click Open manager to open the browser; copy the browser link for bookmarks.

   WITHOUT SERVER: Click Open HTML without server or double-click the HTML file.
   Use Save a copy or the browser file picker instead of automatic local saves.

5. Save (Ctrl+S) writes directly to Game-Manager-Multi-Game.html alongside
   manager.py. Save a copy creates a dated HTML backup in the same folder.

6. Stop server stops it without removing the startup entry. Uninstall / stop
   removes this folder's startup entry and stops its server; no account files
   or backups are deleted. Uninstall before moving or deleting the folder.

No fixed drive letter, no external server, no extra Python packages.
The server listens on your computer only (127.0.0.1), normally port 8765.
If that port is occupied, it selects a free port; the GUI displays the actual
address. A bookmark to 8765 requires this server to be using that port.
Start-Game-Manager.bat is also included for an optional visible console.
The server reloads the HTML interface on each request, preserving upgrades.
server.log records local server startup errors; the launcher maintains a
private local control-state file.

WITHOUT PYTHON
Double-click Game-Manager-Multi-Game.html to use it as a standalone file.
Chrome or Edge may offer direct saving via a file picker; Save a copy downloads
a new HTML file. Other browsers may only support Save a copy.

FEATURES
- Platforms / Services above Games; automatic platform and game tabs.
- Optional manual categories, account search, status filters, sorting.
- Drag dividers at the right of each heading to resize individual columns.
- New accounts use the current local date by default.
- Bulk edit checked accounts; select all visible, replace/add/remove games
  or platforms, update category, status and date.
- Save to TXT: all, filtered or selected accounts; readable or tab-separated.
  Extra private fields are excluded unless explicitly included.
- Custom columns and reviewable HTML merge; TXT, CSV and TSV import.
- Labeled TXT accounts should be separated by a blank line. Examples:
  Game: Example Game
  Username: Example Alias
  Platform: Steam
  Status: UnKnown

PRIVACY
After importing your own data, the HTML and backups contain
plain-text data, not encrypted storage. Do not store sensitive passwords or
recovery codes in it; use a dedicated password manager. Never share a populated
HTML or backup when distributing the blank application.

<img width="1920" height="957" alt="chrome_vhOqXnCxde" src="https://github.com/user-attachments/assets/6b1548b1-ed85-4760-8ea6-a54d36357949" />
