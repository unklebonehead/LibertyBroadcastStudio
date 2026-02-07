# Copyright (C) 2026 Unkle Bonehead
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

import feedparser
import json
import os
import trafilatura # The magic library
from pathlib import Path
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Header, ListView, ListItem, Label, Markdown
from textual import on, work
from textual.binding import Binding

# --- CONFIGURATION ---
HOME = Path.home()
STUDIO_ROOT = HOME / "LibertyBroadcastStudio"
HISTORY_FILE = STUDIO_ROOT / "LibertyFeeds" / "read_history.json"
PREP_DIR = STUDIO_ROOT / "LibertyFeeds" / "show_prep"

FEEDS = {
    "DistroWatch": "https://distrowatch.com/news/dwd.xml",
    "TechCrunch": "https://techcrunch.com/feed/",
    "Wired": "https://www.wired.com/feed/rss",
    "Hacker News": "https://news.ycombinator.com/rss",
    "Ars Technica": "http://feeds.arstechnica.com/arstechnica/index",
}

class LibertyFeeds(App):
    CSS = """
    Screen { background: #121212; color: #e0e0e0; }

    /* LAYOUT */
    #col-feeds { width: 20%; height: 100%; border-right: solid #333333; background: #0d0d0d; }
    #col-headlines { width: 40%; height: 100%; border-right: solid #333333; background: #121212; }
    #col-reader { width: 40%; height: 100%; background: #1a1a1a; }

    /* HEADERS */
    .header-label {
        background: #1f1f1f;
        color: #dcb12d; /* Voltage Gold */
        text-align: center;
        text-style: bold;
        padding: 1;
        border-bottom: solid #333333;
    }

    /* LIST ITEMS */
    ListItem { padding: 1; background: #121212; }
    ListItem:hover { background: #222222; }

    ListView:focus > ListItem.--highlight {
        background: #332b00;
        border-left: solid #ffbf00;
    }

    /* STATUS COLORS */
    .status-new { color: #50fa7b; }
    .status-read { color: #5c6370; }

    /* READER PANE */
    Markdown { padding: 2; color: #abb2bf; }

    /* FOOTER */
    #status-bar { dock: bottom; height: 1; background: #0d0d0d; color: #50fa7b; padding-left: 1; }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh_feed", "Refresh"),
        Binding("left", "focus_left", "Left Column"),
        Binding("right", "focus_right", "Right Column"),
        Binding("s", "save_story", "Save to Prep"),
        Binding("m", "mark_read", "Toggle Read/Unread"),
        Binding("enter", "mark_read", "Toggle Read/Unread"),
        Binding("f", "fetch_full_text", "FETCH FULL TEXT"), # The New Weapon
        Binding("shift+m", "mark_all_read", "Mark All Read"),
        Binding("shift+n", "mark_all_new", "Mark All New"),
    ]

    # STATE
    current_entries = []
    read_history = set()
    current_full_text = "" # Store full text so we don't re-download if we save

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)

        with Horizontal():
            with Vertical(id="col-feeds"):
                yield Label("[ FEEDS ]", classes="header-label")
                yield ListView(id="list-feeds")

            with Vertical(id="col-headlines"):
                yield Label("[ HEADLINES ]", classes="header-label")
                yield ListView(id="list-headlines")

            with Vertical(id="col-reader"):
                yield Label("[ STORY ]", classes="header-label")
                with Vertical(id="reader-container"):
                    yield Markdown("Select a feed...", id="story-view")

        yield Label("Ready.", id="status-bar")

    def on_mount(self):
        self.load_history()
        feed_list = self.query_one("#list-feeds", ListView)
        for name in FEEDS.keys():
            feed_list.append(ListItem(Label(name), name=name))
        feed_list.focus()

    def on_unmount(self):
        self.save_history()

    # --- HISTORY ---
    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    self.read_history = set(json.load(f))
            except: self.read_history = set()

    def save_history(self):
        with open(HISTORY_FILE, "w") as f:
            json.dump(list(self.read_history), f)

    # --- NAVIGATION ---
    def action_focus_left(self):
        if self.query_one("#list-headlines").has_focus:
            self.query_one("#list-feeds").focus()

    def action_focus_right(self):
        if self.query_one("#list-feeds").has_focus:
            self.query_one("#list-headlines").focus()

    # --- WORKERS ---
    @work(exclusive=True)
    async def fetch_rss(self, url: str):
        self.query_one("#status-bar", Label).update(f"Fetching {url}...")

        d = feedparser.parse(url)
        self.current_entries = d.entries

        headline_list = self.query_one("#list-headlines", ListView)
        headline_list.clear()

        if not d.entries:
            headline_list.append(ListItem(Label("No entries found.")))
        else:
            for index, entry in enumerate(d.entries):
                is_read = entry.link in self.read_history
                css_class = "status-read" if is_read else "status-new"
                item = ListItem(Label(entry.title), name=str(index))
                item.add_class(css_class)
                headline_list.append(item)

        self.query_one("#status-bar", Label).update(f"Loaded {len(d.entries)} articles.")
        self.query_one("#list-headlines").focus()
        self.preview_story(0)

    # --- THE FULL TEXT SCRAPER ---
    @work(exclusive=True)
    async def action_fetch_full_text(self):
        """Goes to the website and steals the text."""
        hl_list = self.query_one("#list-headlines", ListView)
        if hl_list.index is None: return

        index = int(hl_list.highlighted_child.name)
        entry = self.current_entries[index]

        self.query_one("#status-bar", Label).update(f"Scraping full text from: {entry.link}...")
        self.notify("Attempting to bypass summary...")

        # 1. Download the HTML
        downloaded = trafilatura.fetch_url(entry.link)

        if downloaded:
            # 2. Extract the text
            result = trafilatura.extract(downloaded)
            if result:
                self.current_full_text = result # Save it

                # Update Display
                content = f"# {entry.title}\n\n"
                content += f"**Source:** {entry.link}\n"
                content += "---\n\n"
                content += result # The full article!

                self.query_one("#story-view", Markdown).update(content)
                self.query_one("#status-bar", Label).update("Full text loaded.")
                self.notify("Full text extracted successfully.")
            else:
                self.notify("Could not extract text. Site might be blocking scrapers.")
        else:
            self.notify("Connection failed.")

    # --- LOGIC ---
    @on(ListView.Highlighted)
    def handle_highlight(self, event: ListView.Highlighted):
        if event.list_view.id == "list-headlines":
            if event.item:
                try:
                    index = int(event.item.name)
                    self.preview_story(index)
                except: pass

    @on(ListView.Selected)
    def handle_selected(self, event: ListView.Selected):
        if event.list_view.id == "list-feeds":
            url = FEEDS[event.item.name]
            self.fetch_rss(url)
        elif event.list_view.id == "list-headlines":
            self.action_mark_read()

    def preview_story(self, index):
        try:
            entry = self.current_entries[index]
            self.current_full_text = entry.get('summary', '') # Reset full text to summary

            content = f"# {entry.title}\n\n"
            content += f"**Source:** {entry.link}\n"
            content += f"**Date:** {entry.get('published', 'Unknown')}\n\n"
            content += "---\n\n"
            content += entry.get('summary', 'No summary available.')
            content += "\n\n*(Press 'F' to fetch full article)*"

            self.query_one("#story-view", Markdown).update(content)
            self.query_one("#status-bar", Label).update(f"Reading: {entry.title}")
        except: pass

    # --- ACTIONS ---
    def action_mark_read(self):
        hl_list = self.query_one("#list-headlines", ListView)
        if hl_list.has_focus and hl_list.highlighted_child:
            item = hl_list.highlighted_child
            index = int(item.name)
            link = self.current_entries[index].link

            if "status-new" in item.classes:
                item.remove_class("status-new"); item.add_class("status-read")
                self.read_history.add(link)
            else:
                item.remove_class("status-read"); item.add_class("status-new")
                self.read_history.discard(link)

    def action_save_story(self):
        hl_list = self.query_one("#list-headlines", ListView)
        if hl_list.index is None: return
        try:
            index = int(hl_list.highlighted_child.name)
            entry = self.current_entries[index]
            Path(PREP_DIR).mkdir(exist_ok=True)
            safe_title = "".join([c for c in entry.title if c.isalpha() or c.isdigit() or c==' ']).rstrip()
            filename = f"{PREP_DIR}/{safe_title.replace(' ', '_')}.md"

            # Use current_full_text so if we scraped it, we save the full version!
            content = f"# {entry.title}\n\nSource: {entry.link}\n\n{self.current_full_text}"

            with open(filename, "w") as f: f.write(content)
            self.notify(f"Saved to {filename}")
        except: self.notify("Error saving.")

    def action_mark_all_read(self):
        for item in self.query_one("#list-headlines", ListView).children:
            item.remove_class("status-new"); item.add_class("status-read")
            try: self.read_history.add(self.current_entries[int(item.name)].link)
            except: pass
        self.notify("All marked as read.")

    def action_mark_all_new(self):
        for item in self.query_one("#list-headlines", ListView).children:
            item.remove_class("status-read"); item.add_class("status-new")
            try: self.read_history.discard(self.current_entries[int(item.name)].link)
            except: pass
        self.notify("All marked as new.")

if __name__ == "__main__":
    app = LibertyFeeds()
    app.run()
