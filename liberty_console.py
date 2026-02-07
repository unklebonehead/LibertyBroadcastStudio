# Copyright (C) 2026 Unkle Bonehead
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

import subprocess
import os
import signal
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Digits, Label, TabbedContent, TabPane, Markdown, TextArea, ContentSwitcher, ListView, ListItem, Button, Static
from textual.reactive import reactive
from textual import on
from datetime import datetime
from pathlib import Path

# NEW IMPORT FOR METADATA
try:
    from mutagen import File
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False

# --- CONFIGURATION (PORTABLE) ---
HOME = Path.home()
STUDIO_ROOT = HOME / "LibertyBroadcastStudio"
LIBERTY_ROOT = STUDIO_ROOT
SHOW_PREP_DIR = STUDIO_ROOT / "LibertyFeeds" / "show_prep"
AUDIO_DIR = STUDIO_ROOT / "Audio"
MUSIC_DIR = STUDIO_ROOT / "Music"
BUTT_PATH = STUDIO_ROOT / "bin" / "butt-1.46.0-x86_64.AppImage" # Butt AppImage or something else. Your choice

# --- ASCII ART ---
LIBERTY_ASCII = """
██╗     ██╗██████╗ ███████╗██████╗ ████████╗██╗   ██╗
██║     ██║██╔══██╗██╔════╝██╔══██╗╚══██╔══╝╚██╗ ██╔╝
██║     ██║██████╔╝█████╗  ██████╔╝   ██║    ╚████╔╝ 
██║     ██║██╔══██╗██╔══╝  ██╔══██╗   ██║     ╚██╔╝  
███████╗██║██████╔╝███████╗██║  ██║   ██║      ██║   
╚══════╝╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝   ╚═╝      ╚═╝   
████████╗██╗   ██╗███╗   ██╗███████╗███████╗         
╚══██╔══╝██║   ██║████╗  ██║██╔════╝██╔════╝         
   ██║   ██║   ██║██╔██╗ ██║█████╗  ███████╗         
   ██║   ██║   ██║██║╚██╗██║██╔══╝  ╚════██║         
   ██║   ╚██████╔╝██║ ╚████║███████╗███████║         
   ╚═╝    ╚═════╝ ╚═╝  ╚═══╝╚══════╝╚══════╝         
"""

# --- CUSTOM HEADER ---
class CustomHeader(Horizontal):
    DEFAULT_CSS = """
    CustomHeader {
        height: 3;
        dock: top;
        background: #002200;
        color: #ffffff;
    }

    #app-title {
        width: 1fr;
        height: 100%;
        content-align: left middle;
        padding-left: 2;
        text-style: bold;
        color: #88ff88;
    }

    #header-controls {
        width: auto;
        height: 100%;
    }
    
    /* NEW MIC STATUS STYLES */
    #mic-status {
        width: 16;
        height: 100%;
        content-align: center middle;
        text-style: bold;
        margin-right: 1;
        background: #333333;
        color: #888888;
        border-left: solid #004400;
    }
    
    #mic-status.on-air {
        background: #ff0000;
        color: #ffffff;
    }

    #mic-status.muted {
        background: #0000aa;
        color: #ffffff;
    }

    #header-timer {
        width: 12;
        height: 100%;
        content-align: center middle;
        background: #001100;
        color: #00ff00;
        text-style: bold;
        border-left: solid #004400;
        border-right: solid #004400;
    }

    #btn-stream {
        height: 100%;
        background: #880000;
        color: #ffffff;
        border: none;
        min-width: 22;
        text-style: bold;
    }
    
    #btn-stream:hover {
        background: #ff0000;
    }
    """
    def compose(self) -> ComposeResult:
        yield Label("LIBERTY CONSOLE v15 (Studio)", id="app-title")
        with Horizontal(id="header-controls"):
            yield Label("MIC CHECK", id="mic-status") # New Widget
            yield Label("WAITING...", id="header-timer")
            yield Button("FIRE STREAM", id="btn-stream")

# --- MAIN APP ---
class LibertyConsole(App):
    CSS = """
    Screen { background: #1c1c1c; color: #00ff00; }
    TabbedContent, ContentSwitcher, TabPane { height: 1fr; }

    /* TIMER (Main Tab View) */
    #timer-container { height: 1fr; align: center middle; border: solid #333333; }
    Digits { text-align: center; color: #00ff00; width: 100%; margin-bottom: 1; }
    #backup-timer { text-align: center; color: #00ff00; text-style: bold; }
    #segment-label { text-align: center; color: #888888; margin-top: 1; text-style: bold; }

    /* EDITORS */
    Markdown { height: 1fr; background: #262626; color: #e6e6e6; padding: 2; border: solid #00ff00; }
    #notes-editor, TextArea { height: 1fr; background: #262626; color: #ffffff; border: solid #00ff00; }
    TextArea:focus { border: double #ffffff; }

    /* SPLIT PANES */
    .split-container { height: 1fr; }
    .sidebar-list { width: 40%; height: 100%; border-right: solid #00ff00; background: #0d0d0d; }
    .content-area { width: 60%; height: 100%; background: #1a1a1a; align: center middle; }
    .content-area-prep { width: 60%; height: 100%; background: #1a1a1a; }

    /* SOUNDBOARD SPECIFIC */
    #sb-controls { width: 100%; align: center middle; margin-top: 2; }
    Button { background: #004400; color: #ffffff; border: none; }
    Button:hover { background: #006600; }
    #sb-pause-btn { width: 20; }
    .paused { background: #aa4400; }

    /* JUKEBOX SPECIFIC - METADATA */
    #metadata-container { width: 80%; height: auto; border: solid #00ff00; padding: 1; background: #0d0d0d; margin-bottom: 2; }
    .meta-label { color: #888888; text-style: bold; }
    .meta-value { color: #ffffff; margin-bottom: 1; }
    
    #art-box { 
        height: 14; 
        border: none; 
        color: #00ff00; 
        text-align: center;
        background: #0d0d0d;
        padding-top: 1;
    }
    
    #now-playing-music { color: #00ffff; text-style: bold; margin-bottom: 2; text-align: center; }
    #music-status { color: #888888; }

    /* LIST ITEMS */
    ListItem { padding: 1; color: #888888; }
    ListItem:hover { background: #222222; }
    ListView:focus > ListItem.--highlight { background: #004400; color: #ffffff; text-style: bold; border-left: solid #00ff00; }

    /* ALERTS */
    .flash { background: #ff0000; }
    .alarm { background: #b90000; }
    .alarm Digits { color: #000000; }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("f1", "switch_to_timer", "Timer"),
        ("f2", "switch_to_notes", "Run Sheet"),
        ("f3", "switch_to_scratch", "Scratchpad"),
        ("f4", "switch_to_prep", "Show Prep"),
        ("f5", "switch_to_sound", "Soundboard"),
        ("f6", "switch_to_jukebox", "Jukebox"),
        ("e", "toggle_edit_mode", "Edit Notes"),
        ("escape", "exit_edit_mode", "View Notes"),
        ("r", "refresh_files", "Refresh Lists"),
        ("space", "handle_space", "Pause (Context)"), 
        ("s", "stop_music", "Stop Music"),
        ("m", "toggle_mic", "Mute Mic"), # NEW BINDING
    ]

    # STATE
    time_left = reactive(900)
    segment = reactive(1)
    is_alarm_active = False

    # PROCESSES
    soundboard_process = None
    jukebox_process = None
    
    # PLAYBACK STATE
    music_paused = False
    sb_paused = False
    mic_muted = False # Track Mic State

    def compose(self) -> ComposeResult:
        yield CustomHeader()

        with TabbedContent(initial="timer", id="main-tabs"):

            # --- TAB 1: TIMER ---
            with TabPane("TIMER [F1]", id="timer"):
                with Container(id="timer-container"):
                    yield Digits("15:00", id="clock")
                    yield Label("--:--", id="backup-timer")
                    yield Label("SEGMENT: 1 / 4", id="segment-label")

            # --- TAB 2: RUN SHEET ---
            with TabPane("RUN SHEET [F2]", id="notes"):
                with ContentSwitcher(initial="md-view", id="notes-switcher"):
                    yield Markdown(id="md-view")
                    yield TextArea(id="notes-editor")

            # --- TAB 3: SCRATCHPAD ---
            with TabPane("SCRATCHPAD [F3]", id="scratch"):
                yield TextArea(id="scratch-pad")

            # --- TAB 4: PREP ---
            with TabPane("SHOW PREP [F4]", id="prep"):
                with Horizontal(classes="split-container"):
                    with Vertical(classes="sidebar-list"):
                        yield Label("[ PREP FILES ]", classes="header-label")
                        yield ListView(id="prep-list")
                    with Vertical(classes="content-area-prep"):
                        yield Markdown("Select a file...", id="prep-viewer")

            # --- TAB 5: SOUNDBOARD ---
            with TabPane("SOUNDBOARD [F5]", id="sound"):
                with Horizontal(classes="split-container"):
                    with Vertical(classes="sidebar-list"):
                        yield Label("[ CLIPS & BUMPERS ]", classes="header-label")
                        yield ListView(id="sound-list")
                    with Vertical(classes="content-area"):
                        yield Label("SOUNDBOARD READY", id="sb-status")
                        with Container(id="sb-controls"):
                             yield Button("PAUSE CLIP", id="sb-pause-btn", variant="primary")

            # --- TAB 6: JUKEBOX ---
            with TabPane("JUKEBOX [F6]", id="jukebox"):
                with Horizontal(classes="split-container"):
                    with Vertical(classes="sidebar-list"):
                        yield Label("[ MUSIC LIBRARY ]", classes="header-label")
                        yield ListView(id="music-list")
                    with Vertical(classes="content-area"):
                        with Vertical(id="metadata-container"):
                            yield Static(LIBERTY_ASCII, id="art-box")
                            yield Label("TITLE:", classes="meta-label")
                            yield Label("-", id="meta-title", classes="meta-value")
                            yield Label("ARTIST:", classes="meta-label")
                            yield Label("-", id="meta-artist", classes="meta-value")
                            yield Label("ALBUM:", classes="meta-label")
                            yield Label("-", id="meta-album", classes="meta-value")
                        
                        yield Label("NO DISC", id="now-playing-music")
                        yield Label("SPACE: Pause | S: Stop | ENTER: Play", id="music-status")

        yield Label("F1-F6: Tabs | M: Mute Mic | SPACE: Pause | S: Stop Music | Q: Quit", classes="footer")

    def on_mount(self):
        self.init_audio_studio()
        self.check_mic_status() # Check initial state
        self.set_interval(1, self.tick)
        self.load_files()
        self.refresh_all_lists()

    def init_audio_studio(self):
        # Dynamically locate the init script
        init_script = LIBERTY_ROOT / "bin" / "init_studio_audio.sh"
        if init_script.exists() and os.access(init_script, os.X_OK):
            try:
                subprocess.run([str(init_script)], check=True)
                self.notify("AUDIO STUDIO INITIALIZED", severity="information")
            except subprocess.CalledProcessError:
                self.notify("AUDIO SCRIPT FAILED", severity="error")
        else:
            self.notify(f"Audio Script Not Found: {init_script}", severity="warning")

    # --- MIC MUTE LOGIC ---
    def action_toggle_mic(self):
        # Toggle default source mute
        try:
            subprocess.run(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"], check=True)
            self.check_mic_status() # Update UI
        except Exception as e:
            self.notify(f"Mic Error: {e}", severity="error")

    def check_mic_status(self):
        # Read status from pactl
        try:
            result = subprocess.run(["pactl", "get-source-mute", "@DEFAULT_SOURCE@"], capture_output=True, text=True)
            output = result.stdout.strip()
            
            mic_label = self.query_one("#mic-status", Label)
            
            if "yes" in output: # Muted
                self.mic_muted = True
                mic_label.update("[ MUTED ]")
                mic_label.remove_class("on-air")
                mic_label.add_class("muted")
            else: # Live
                self.mic_muted = False
                mic_label.update("[ ON AIR ]")
                mic_label.remove_class("muted")
                mic_label.add_class("on-air")
                
        except:
            self.query_one("#mic-status", Label).update("[ ? ]")

    # --- BUTT LAUNCHER ---
    @on(Button.Pressed, "#btn-stream")
    def launch_butt_app(self):
        if os.path.exists(BUTT_PATH):
            try:
                subprocess.Popen([BUTT_PATH], start_new_session=True)
                self.notify("STREAMING APP LAUNCHED", severity="information")
            except Exception as e:
                self.notify(f"Error launching butt: {e}", severity="error")
        else:
            self.notify(f"butt AppImage not found at:\n{BUTT_PATH}", severity="error")

    # --- LIST MANAGEMENT ---
    def refresh_all_lists(self):
        prep_list = self.query_one("#prep-list", ListView)
        prep_list.clear()
        if SHOW_PREP_DIR.exists():
            for file in sorted(SHOW_PREP_DIR.glob("*.md")):
                prep_list.append(ListItem(Label(file.name), name=str(file)))

        sound_list = self.query_one("#sound-list", ListView)
        sound_list.clear()
        if AUDIO_DIR.exists():
            for file in sorted(list(AUDIO_DIR.glob("*.mp3")) + list(AUDIO_DIR.glob("*.wav"))):
                sound_list.append(ListItem(Label(file.name), name=str(file)))

        music_list = self.query_one("#music-list", ListView)
        music_list.clear()
        if MUSIC_DIR.exists():
            music_files = sorted(list(MUSIC_DIR.rglob("*.mp3")) + list(MUSIC_DIR.rglob("*.flac")) + list(MUSIC_DIR.rglob("*.ogg")))
            for file in music_files:
                music_list.append(ListItem(Label(file.name), name=str(file)))

    def action_refresh_files(self):
        self.refresh_all_lists()
        self.notify("Libraries Refreshed")

    # --- AUDIO ENGINES (Soundboard & Jukebox) ---
    def play_soundboard(self, file_path):
        if self.soundboard_process:
            self.soundboard_process.terminate()

        try:
            self.soundboard_process = subprocess.Popen(
                [
                    "mpv", 
                    "--no-video",
                    "--volume=60", 
                    "--audio-device=pulse/LibertyBroadcast", # Audio Routing
                    str(file_path)
                ],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self.sb_paused = False
            self.query_one("#sb-status", Label).update(f"PLAYING: {file_path.name}")
            self.query_one("#sb-pause-btn", Button).label = "PAUSE CLIP"
        except: pass

    @on(Button.Pressed, "#sb-pause-btn")
    def toggle_sb_pause_click(self):
        self.toggle_soundboard_pause()

    def toggle_soundboard_pause(self):
        if self.soundboard_process and self.soundboard_process.poll() is None:
            try:
                if self.sb_paused:
                    os.kill(self.soundboard_process.pid, signal.SIGCONT)
                    self.sb_paused = False
                    status = "PLAYING"
                    btn_label = "PAUSE CLIP"
                else:
                    os.kill(self.soundboard_process.pid, signal.SIGSTOP)
                    self.sb_paused = True
                    status = "PAUSED"
                    btn_label = "RESUME"
                
                self.query_one("#sb-status", Label).update(status)
                self.query_one("#sb-pause-btn", Button).label = btn_label
            except Exception as e: 
                self.notify(f"Pause Error: {e}")

    def play_music(self, file_path):
        self.action_stop_music()
        self.update_metadata(file_path)

        try:
            self.jukebox_process = subprocess.Popen(
                [
                    "mpv", 
                    "--no-video",
                    "--volume=60", 
                    "--audio-device=pulse/LibertyBroadcast", # Audio Routing
                    str(file_path)
                ],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self.music_paused = False
            self.query_one("#now-playing-music", Label).update(f"{file_path.name}")
            self.query_one("#music-status", Label).update("PLAYING")
        except Exception as e:
            self.query_one("#music-status", Label).update(f"Error: {e}")

    def update_metadata(self, file_path):
        self.query_one("#meta-title", Label).update("-")
        self.query_one("#meta-artist", Label).update("-")
        self.query_one("#meta-album", Label).update("-")
        self.query_one("#art-box", Static).update(LIBERTY_ASCII)

        if MUTAGEN_AVAILABLE:
            try:
                audio = File(file_path, easy=True)
                if audio:
                    title = audio.get("title", [file_path.stem])[0]
                    artist = audio.get("artist", ["Unknown"])[0]
                    album = audio.get("album", ["Unknown"])[0]
                    
                    self.query_one("#meta-title", Label).update(title)
                    self.query_one("#meta-artist", Label).update(artist)
                    self.query_one("#meta-album", Label).update(album)
            except: pass

    def action_handle_space(self):
        active_tab = self.query_one("#main-tabs", TabbedContent).active
        if active_tab == "sound":
            self.toggle_soundboard_pause()
        elif active_tab == "jukebox":
            self.toggle_jukebox_pause()
        else:
            self.toggle_jukebox_pause()

    def toggle_jukebox_pause(self):
        if self.jukebox_process and self.jukebox_process.poll() is None:
            try:
                if self.music_paused:
                    os.kill(self.jukebox_process.pid, signal.SIGCONT)
                    self.music_paused = False
                    status = "PLAYING"
                else:
                    os.kill(self.jukebox_process.pid, signal.SIGSTOP)
                    self.music_paused = True
                    status = "PAUSED"
                
                self.query_one("#music-status", Label).update(status)
            except Exception as e:
                self.notify(f"Pause Error: {e}")

    def action_stop_music(self):
        if self.jukebox_process:
            self.jukebox_process.terminate()
            self.jukebox_process = None
            self.query_one("#now-playing-music", Label).update("STOPPED")
            self.query_one("#music-status", Label).update("READY")
            self.query_one("#meta-title", Label).update("-")
            self.query_one("#meta-artist", Label).update("-")

    # --- EVENT HANDLERS & NAV ---
    @on(ListView.Selected)
    def handle_list_selection(self, event: ListView.Selected):
        if event.list_view.id == "sound-list":
            self.play_soundboard(Path(event.item.name))
        elif event.list_view.id == "music-list":
            self.play_music(Path(event.item.name))

    @on(ListView.Highlighted)
    def handle_prep_highlight(self, event: ListView.Highlighted):
        if event.list_view.id == "prep-list" and event.item.name:
            try: self.query_one("#prep-viewer", Markdown).update(Path(event.item.name).read_text())
            except: pass

    def action_switch_to_timer(self): self.query_one("#main-tabs", TabbedContent).active = "timer"
    def action_switch_to_notes(self): self.query_one("#main-tabs", TabbedContent).active = "notes"
    def action_switch_to_scratch(self): self.query_one("#main-tabs", TabbedContent).active = "scratch"
    def action_switch_to_prep(self): self.query_one("#main-tabs", TabbedContent).active = "prep"
    def action_switch_to_sound(self): self.query_one("#main-tabs", TabbedContent).active = "sound"
    def action_switch_to_jukebox(self): self.query_one("#main-tabs", TabbedContent).active = "jukebox"

    @on(TabbedContent.TabActivated)
    def handle_tab_switch(self, event: TabbedContent.TabActivated):
        if event.pane.id == "scratch": self.query_one("#scratch-pad", TextArea).focus()
        elif event.pane.id == "prep": self.query_one("#prep-list", ListView).focus()
        elif event.pane.id == "sound": self.query_one("#sound-list", ListView).focus()
        elif event.pane.id == "jukebox": self.query_one("#music-list", ListView).focus()
        
    def action_toggle_edit_mode(self):
        if self.query_one("#main-tabs", TabbedContent).active != "notes": return
        sw = self.query_one("#notes-switcher", ContentSwitcher)
        if sw.current == "md-view":
            sw.current = "notes-editor"
            self.query_one("#notes-editor", TextArea).focus()
        else:
            self.action_exit_edit_mode()

    def action_exit_edit_mode(self):
        sw = self.query_one("#notes-switcher", ContentSwitcher)
        if sw.current == "notes-editor":
            self.query_one("#md-view", Markdown).update(self.query_one("#notes-editor", TextArea).text)
            sw.current = "md-view"
            self.query_one("#md-view", Markdown).focus()
            
    @on(TextArea.Changed)
    def handle_text_changes(self, event: TextArea.Changed):
        if event.text_area.id == "scratch-pad":
            Path("scratchpad.txt").write_text(event.text_area.text)
        elif event.text_area.id == "notes-editor":
            Path("show_notes.md").write_text(event.text_area.text)

    # --- TIMER LOGIC (UPDATED FOR HEADER) ---
    def tick(self):
        if not self.is_alarm_active:
            self.time_left -= 1

    def watch_time_left(self, time_left):
        m, s = divmod(time_left, 60)
        time_str = f"{m:02d}:{s:02d}"
        
        # Update Main Timer Tab
        try:
            self.query_one("#clock", Digits).update(time_str)
            self.query_one("#backup-timer", Label).update(f"BACKUP: {time_str}")
        except: pass

        # Update Header Timer (NEW)
        try:
            self.query_one("#header-timer", Label).update(time_str)
        except: pass

        if time_left == 10 or (0 < time_left <= 5):
            self.trigger_flash()
        elif time_left <= 0:
            self.trigger_alarm()

    def trigger_flash(self):
        self.screen.add_class("flash")
        self.set_timer(0.2, lambda: self.screen.remove_class("flash"))

    def trigger_alarm(self):
        self.is_alarm_active = True
        self.screen.add_class("alarm")
        self.query_one("#clock", Digits).update("WRAP")
        self.query_one("#header-timer", Label).update("WRAP") 
        self.set_timer(30.0, self.reset_timer)

    def reset_timer(self):
        self.screen.remove_class("alarm")
        self.is_alarm_active = False
        self.time_left = 900
        self.segment += 1
        if self.segment > 4:
            self.segment = 1
        self.query_one("#segment-label", Label).update(f"SEGMENT: {self.segment} / 4")
        
    def load_files(self):
        try:
            self.query_one("#md-view", Markdown).update(Path("show_notes.md").read_text())
            self.query_one("#notes-editor", TextArea).text = Path("show_notes.md").read_text()
        except: pass
        try:
            self.query_one("#scratch-pad", TextArea).text = Path("scratchpad.txt").read_text()
        except: pass

if __name__ == "__main__":
    app = LibertyConsole()
    app.run()
