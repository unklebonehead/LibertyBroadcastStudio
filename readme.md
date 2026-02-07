# **LibertyBroadcastStudio**

A streamlined, TUI-based (Terminal User Interface) production suite for preparing and broadcasting live or recorded audio. Designed for independent broadcasters who value local-first, open-source tools and a keyboard-centric workflow.

![](screenshot.png)

## **🛠 Included Tools**

* **LibertyFeeds**: A high-efficiency RSS reader. Features include one-key "Save to Prep" and a "Fetch Full Text" mode (using Trafilatura) to bypass truncated summaries.  
* **LibertyConsole**: The central broadcast hub. Includes a 4-segment show timer with "The Pre-Trip" functionality, a clip soundboard, a music jukebox with metadata support, and integrated mic-mute controls.

## **📂 Project Structure**

To ensure all scripts can find your media and notes, maintain the following directory layout in your home folder:

Plaintext

\~/LibertyBroadcastStudio/  
├── Audio/                      \# Soundboard clips (.mp3, .wav)  
├── Music/                      \# Music library (.mp3, .flac, .ogg)  
├── bin/  
│   └── init\_studio\_audio.sh    \# Audio routing script  
├── LibertyFeeds/  
│   ├── liberty\_feeds.py  
│   └── show\_prep/              \# Destination for scraped stories  
├── liberty\_console.py          \# Main Studio interface  
└── README.md

## **⚙️ Requirements**

### **System Dependencies**

* **Linux Distribution**: Proudly built on [**OpenMandriva**](https://openmandriva.org).  
* **Audio Engine**: mpv (must be installed and in your $PATH).  
* **Audio Routing**: pactl (PulseAudio/PipeWire) and easyeffects.  
* **Broadcasting**: butt (Broadcast Using This Tool).

### **Python Libraries**

Bash

```
pip install textual feedparser trafilatura mutagen
```


## **🚀 Initial Setup**

1. **Permissions**: Make the audio initialization script executable:  
   Bash  
   
```
chmod \+x \~/LibertyBroadcastStudio/bin/init\_studio\_audio.sh
```


2. **Audio Routing**: Run the script before opening the console to create the LibertyBroadcast virtual sink:  
   Bash  
   
```
./bin/init\_studio\_audio.sh
```


3. **Broadcasting Tool**: Download the butt AppImage and place it in the bin/ folder. Ensure it is named or linked correctly for the BUTT\_PATH in liberty\_console.py.

## **🎙️ Workflow: The "Pre-Trip"**

1. **Prep**: 

Run 
```
python3 LibertyFeeds/liberty\_feeds.py
```
 

Browse your feeds, use F to grab full articles, and S to save them to your show\_prep folder.
  
2. **Broadcast/Record**: 

Run 

```
python3 liberty\_console.py
```


Use the **F4** tab to view your saved stories and the **F1** tab to manage your segment timing.

To navigate the **Liberty Console**, you can use the following keybindings to switch between views and manage your broadcast:

### **Tab Navigation (Switching Views)**

* **F1**: Switch to the **Timer** tab for segment tracking.  
* **F2**: Switch to the **Run Sheet** to view or edit your show notes.  
* **F3**: Switch to the **Scratchpad** for quick, temporary notes.  
* **F4**: Switch to the **Show Prep** tab to view files gathered from LibertyFeeds.  
* **F5**: Switch to the **Soundboard** for clips and bumpers.  
* **F6**: Switch to the **Jukebox** music library.

### **Editing & Refreshing**

* **e**: Toggle **Edit Mode** while on the Run Sheet tab.  
* **escape**: Exit Edit Mode and return to the **Markdown view** of your notes.  
* **r**: **Refresh** your file lists (Soundboard, Jukebox, and Prep files).

### **Audio & System Controls**

* **m**: **Mute/Unmute** your microphone.  
* **space**: **Pause/Resume** audio (context-aware for both Soundboard and Jukebox).  
* **s**: **Stop** music playback in the Jukebox.  
* **q**: **Quit** the Liberty Console application.


## 📜 License

This project is licensed under the GNU General Public License v3.0. See the [LICENSE](LICENSE) file for details.