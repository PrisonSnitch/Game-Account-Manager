"""Game Account Manager v1.2.4 - optional Windows server launcher."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
import webbrowser

BASE = Path(__file__).resolve().parent
PAGE = BASE / "Game-Manager-Multi-Game.html"
STATE = BASE / ".game-manager-server.json"
LOG = BASE / "server.log"
APP = "GameAccountManager-" + hashlib.sha256(os.path.normcase(str(BASE)).encode()).hexdigest()[:12]
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def pythonw():
    executable = Path(sys.executable)
    candidate = executable.with_name("pythonw.exe")
    return str(candidate if os.name == "nt" and candidate.exists() else executable)

def server_state():
    try:
        s = json.loads(STATE.read_text(encoding="utf-8"))
        if not isinstance(s.get("port"), int) or not 1 <= s["port"] <= 65535:
            return None
        if not isinstance(s.get("token"), str) or len(s["token"]) != 64:
            return None
        return s
    except (OSError, ValueError, TypeError):
        return None

def control(state, action):
    req = urllib.request.Request(
        f"http://127.0.0.1:{state['port']}/_launcher/{action}",
        headers={"X-Launcher-Token": state["token"]},
        method="POST" if action == "stop" else "GET",
        data=b"" if action == "stop" else None,
    )
    try:
        with HTTP.open(req, timeout=0.7) as res:
            result = json.loads(res.read(1024))
            return result.get("stopping" if action == "stop" else "running") is True
    except (OSError, ValueError, urllib.error.URLError):
        return False

def running_server():
    state = server_state()
    return state if state and control(state, "status") else None

def start_server():
    active = running_server()
    if active:
        return active
    if not PAGE.is_file() or not (BASE / "manager.py").is_file():
        raise RuntimeError("Extract the complete ZIP, including manager.py and the HTML file.")
    # The server itself owns an OS lock to prevent simultaneous launches.
    with LOG.open("ab") as log:
        child = subprocess.Popen(
            [pythonw(), str(BASE / "manager.py"), "--no-browser"],
            cwd=BASE, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    for _ in range(45):
        time.sleep(0.2)
        active = running_server()
        if active:
            return active
        if child.poll() is not None:
            # A concurrent launch may still be publishing its state.
            for _ in range(8):
                time.sleep(0.2)
                active = running_server()
                if active:
                    return active
            break
    raise RuntimeError("Server did not start. Check server.log in the application folder.")

def stop_server():
    active = running_server()
    if active is None:
        return
    if not control(active, "stop"):
        raise RuntimeError("The server did not acknowledge the stop request. No process was terminated.")
    for _ in range(85):
        time.sleep(0.2)
        if not running_server():
            return
    raise RuntimeError("Server is still shutting down. Try again shortly.")

def startup_command():
    return subprocess.list2cmdline([pythonw(), str(Path(__file__).resolve()), "--start-only"])

def startup_enabled():
    if os.name != "nt":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, APP)
        return value == startup_command()
    except FileNotFoundError:
        return False

def install_startup():
    if os.name != "nt":
        raise RuntimeError("Windows startup installation is only available on Windows.")
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, APP, 0, winreg.REG_SZ, startup_command())

def uninstall_startup():
    if os.name != "nt":
        return
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, APP)
    except FileNotFoundError:
        pass

def url_for(state):
    return f"http://127.0.0.1:{state['port']}/"

def main():
    if "--start-only" in sys.argv:
        try:
            start_server()
        except Exception as e:
            with LOG.open("a", encoding="utf-8") as log:
                log.write("Auto-start: "+str(e)+"\n")
            raise SystemExit(1)
        return
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("Game Account Manager | Server Launcher")
    root.geometry("610x450")
    root.minsize(560, 430)
    root.configure(bg="#101621")
    root.option_add("*Font", ("Segoe UI", 10))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background="#101621")
    style.configure("TLabel", background="#101621", foreground="#edf4ff")
    style.configure("Muted.TLabel", foreground="#abbcd2")
    style.configure("TButton", background="#223149", foreground="#edf4ff", padding=9, borderwidth=0)
    style.map("TButton", background=[("active","#344760"),("disabled","#1a2432")], foreground=[("disabled","#708093")])
    style.configure("Accent.TButton", background="#71ebce", foreground="#082e2c", padding=9)
    style.map("Accent.TButton", background=[("active","#8af6dc"),("disabled","#284e4c")])
    mainframe = ttk.Frame(root, padding=22)
    mainframe.pack(fill="both", expand=True)
    ttk.Label(mainframe, text="Game Account Manager", font=("Segoe UI",21,"bold")).pack(anchor="w")
    ttk.Label(mainframe, text="Server launcher • v1.2.4", style="Muted.TLabel").pack(anchor="w", pady=(0,16))
    status = tk.StringVar(value="Checking server…")
    startup = tk.StringVar(value="")
    addr = tk.StringVar(value="Not running")
    state_label = ttk.Label(mainframe, textvariable=status, font=("Segoe UI",14,"bold"))
    state_label.pack(anchor="w")
    ttk.Label(mainframe, textvariable=addr, style="Muted.TLabel").pack(anchor="w", pady=(2,3))
    ttk.Label(mainframe, textvariable=startup, style="Muted.TLabel").pack(anchor="w", pady=(0,11))
    actions = ttk.Frame(mainframe); actions.pack(fill="x")
    for col in range(3): actions.columnconfigure(col, weight=1, uniform="actions")
    buttons = {}
    def make(label, key, command, row, col, span=1, accent=False):
        b=ttk.Button(actions,text=label,command=command,style="Accent.TButton" if accent else "TButton")
        b.grid(row=row,column=col,columnspan=span,sticky="ew",padx=3,pady=4)
        buttons[key]=b
    busy=False
    current=None
    def refresh():
        nonlocal current
        if busy:return
        current=running_server()
        installed=startup_enabled()
        status.set("Server running" if current else "Server stopped")
        state_label.configure(foreground="#71ebce" if current else "#ffca92")
        addr.set(url_for(current) if current else "Start the server to open your browser shortcut.")
        startup.set("Windows startup: Installed" if installed else "Windows startup: Not installed (portable mode)")
        for key,on in {"start":not current,"stop":bool(current),"open":True,"install":not installed and os.name=="nt","uninstall":installed or bool(current),"standalone":True,"copy":bool(current)}.items():
            buttons[key].configure(state="normal" if on else "disabled")
    def tick():
        try: refresh()
        except OSError as e: status.set("Startup status unavailable: "+str(e))
        root.after(1500,tick)
    def run_task(label,fn,open_after=False):
        nonlocal busy
        if busy:return
        busy=True;status.set(label)
        for b in buttons.values():b.configure(state="disabled")
        def worker():
            error=None;result=None
            try: result=fn()
            except Exception as e:error=str(e)
            def done():
                nonlocal busy
                busy=False
                try: refresh()
                except OSError as e:status.set(str(e))
                if error:messagebox.showerror("Game Account Manager",error,parent=root)
                elif open_after and result:webbrowser.open(url_for(result))
            try:root.after(0,done)
            except (RuntimeError,tk.TclError):pass
        threading.Thread(target=worker,daemon=True).start()
    def install():
        if messagebox.askyesno("Install server at Windows startup","Automatically start the local server when you sign in? No administrator access is needed. Keep this folder in its current location.",parent=root):
            run_task("Installing startup…",lambda:(install_startup(),start_server())[1])
    def uninstall():
        if messagebox.askyesno("Uninstall startup / stop server","Save any open account edits first. Remove this folder's startup entry and stop its server? Account files and backups will not be deleted.",parent=root):
            run_task("Removing startup…",lambda:(uninstall_startup(),stop_server()))
    def stop():
        if messagebox.askyesno("Stop server","Make sure your account edits are saved. Stop the local server?",parent=root):
            run_task("Stopping…",stop_server)
    def copy_url():
        if current:
            root.clipboard_clear();root.clipboard_append(url_for(current))
    make("Start server","start",lambda:run_task("Starting…",start_server),0,0)
    make("Stop server","stop",stop,0,1)
    make("Open manager","open",lambda:run_task("Opening…",start_server,True),0,2,accent=True)
    make("Install on startup","install",install,1,0)
    make("Uninstall / stop","uninstall",uninstall,1,1)
    make("Copy browser link","copy",copy_url,1,2)
    make("Open HTML without server","standalone",lambda:webbrowser.open(PAGE.as_uri()),2,0,span=3)
    ttk.Label(mainframe,text="Account file:",style="Muted.TLabel").pack(anchor="w",pady=(16,2))
    ttk.Label(mainframe,text=str(PAGE),wraplength=540).pack(anchor="w")
    ttk.Label(mainframe,text="Closing this window leaves the server running. Stop it here when finished. Startup installation is optional.",wraplength=540,style="Muted.TLabel").pack(anchor="w",pady=(12,0))
    tick()
    root.mainloop()

if __name__ == "__main__":
    main()
