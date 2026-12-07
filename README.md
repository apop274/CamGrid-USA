# CamGrid // USA

**Watch thousands of live public traffic cameras across the United States from one map.**

CamGrid USA puts **10,000+ public traffic cameras** from **10 states** on a single dark map, and **3,000+ of them stream live video**. Click any dot to watch that highway or intersection right now, build a control-room wall of feeds, or turn on Patrol and let it tour the country for you.

It's one Python file. Nothing to install, no accounts, no API keys needed to get started.

![CamGrid USA: live video from I-405 at Beach Blvd, California](screenshot-california.jpg)

<p align="center">
  <img src="screenshot-tennessee.jpg" width="32%" alt="Live video: I-24 at Highway 96, Tennessee">
  <img src="screenshot-nyc.jpg" width="32%" alt="NYC DOT camera: McGuinness Blvd at Greenpoint Ave, Brooklyn">
  <img src="screenshot-midwest.jpg" width="32%" alt="Live video: I-24 at the Georgia–Tennessee state line">
</p>
<p align="center"><sub>Live video on I-24 in Tennessee · McGuinness Blvd, Brooklyn (NYC DOT) · I-24 at the GA–TN state line</sub></p>

---

## Contents

1. [What you can see](#what-you-can-see)
2. [Download & run](#download--run) (start here)
3. [How to use it](#how-to-use-it)
4. [Coverage: which states are included](#coverage-which-states-are-included)
5. [Add more states (optional, free)](#add-more-states-optional-free)
6. [How it works](#how-it-works)
7. [Troubleshooting](#troubleshooting)
8. [Credits & responsible use](#credits--responsible-use)

---

## What you can see

- 🗺️ **10,670 cameras on one map**, colored by state
- 🔴 **3,285 live video streams.** Red dots are real moving video, not just still photos.
- 🔍 **Search** any highway, road, city, or state: `I-405`, `Golden Gate`, `Nashville`, `Broadway`
- 📍 **Jump to** any state in one click
- 🧱 **Wall mode** puts up to 12 live feeds in a grid, like a traffic control room
- 🛰️ **Patrol mode** flies to a random camera somewhere in the country every 10 seconds
- 🎬 **Video only** hides everything except live video cameras

*(Numbers are from a recent run. They change slightly day to day as cameras go on and offline.)*

---

## Download & run

### Step 1: Download

**Easiest (no git needed):**
1. At the top of this page, click the green **`<> Code`** button.
2. Click **Download ZIP**.
3. Unzip it anywhere, for example your Desktop.

**Or with git:**
```bash
git clone https://github.com/apop274/CamGrid-USA.git
cd CamGrid-USA
```

### Step 2: Make sure you have Python 3

Open a terminal (on Windows, search for **cmd**) and type:

```
python --version
```

- If you see **`Python 3.8`** or higher, you're ready.
- If it says *"not found"* or opens the Microsoft Store, install Python from **[python.org/downloads](https://www.python.org/downloads/)**.
  ⚠️ **On the first install screen, check the box "Add python.exe to PATH."** This is the step people miss.

That's the only requirement. CamGrid uses Python's built-in libraries, so there's no `pip install`.

### Step 3: Run it

| Your computer | What to do |
|---|---|
| **Windows** | Double-click **`run_camgrid_usa.bat`** in the folder |
| **Mac / Linux** | Open Terminal in the folder and run `python3 CamGrid_USA.py` |
| **Any (terminal)** | `python CamGrid_USA.py` (or `py CamGrid_USA.py` on Windows) |

Your browser opens **http://127.0.0.1:8778** automatically. The **first launch takes about 20 seconds** while it downloads every state's camera list. After that it starts much faster.

The terminal shows what loaded:

```
CAMGRID // USA
Loading camera networks (first run can take ~20 s)...
  OK NYC DOT                     976 cameras   live
  OK Caltrans (live)            3624 cameras   live
  OK OpenTrafficCamMap          6070 cameras   live
  Total: 10670 cameras
Serving at http://127.0.0.1:8778  -  press Ctrl+C to stop.
```

**To stop it:** click the terminal window and press **Ctrl+C**, or just close it.

---

## How to use it

### The map

- **Drag** to move and **scroll** to zoom. Dots get bigger as you zoom in.
- **Hover** over a dot to see the camera's name. If it says **VIDEO**, it streams live video.
- **Dot colors:**
  - 🔴 **Red** = live **video** stream
  - **Any other color** = a **snapshot** camera (a still photo that refreshes every few seconds), colored by state

### Watching a camera

**Click any dot** and the viewer opens on the right:

- A red **VIDEO** tag means real live video; a green **SNAPSHOT** tag means refreshing photos.
- **Below the picture:** camera name, state, road or area, and which network it comes from.
- **Bottom of the feed:** a **● LIVE** marker, your computer's clock, and the camera's GPS coordinates. Many cameras also stamp their own time on the image, so you can compare.
- **Top right:** a short ID like `CA-04335` (state + camera number in CamGrid).

Buttons under the feed:

| Button | What it does |
|---|---|
| **PIN TO WALL** | adds this feed to your wall of live feeds |
| **ZOOM MAP** | flies the map down to street level at this camera |
| **SWITCH TO SNAPSHOT / VIDEO** | for cameras that have both, toggles between them |

Click another dot any time to switch cameras. Press **Esc** or **×** to close the viewer.

### Finding a place

- **JUMP TO:** pick a state from the dropdown and the map flies there.
- **STATES chips:** click a chip (like `CA 3,624`) to hide or show that state. Click **all** to bring everything back.
- **LOCATE (search):** start typing and matches appear instantly. Press **Enter** for the top result. It searches camera names, roads and areas, and state names.

| Try searching | You'll find |
|---|---|
| `I-405` or `I-5` | California freeway cameras |
| `I-24` or `Nashville` | Tennessee interstate cams (many with live video) |
| `Golden Gate` / `Bay Bridge` | San Francisco Bay Area |
| `Broadway` / `FDR` / `BQE` | New York City |
| `Waikiki` / `Ala Moana` | Honolulu, Hawaii |
| `Seattle` / `I-90` | Washington State |
| `Columbus` / `Cincinnati` | Ohio |
| `Louisville` | Kentucky |
| `Phoenix` | Arizona |
| `Tennessee`, `Ohio`, … | everything in that state |

A **▶** next to a search result means that camera has live video.

### Modes

| Button | What it does |
|---|---|
| **VIDEO ONLY** | hides snapshot cameras so only the 3,000+ live video streams are left |
| **PATROL** | every 10 seconds, flies to a random camera and opens it. Respects your state filters and Video Only. Click again to stop. |
| **WALL (n)** | shows or hides your wall of pinned feeds |
| **CLEAR** | removes everything from the wall |

**Wall tips:** you can pin up to 12 feeds, and video and snapshot feeds can mix. Click a tile to open it big, or its **×** to remove it. Your wall is saved, so it's still there next time you open CamGrid.

### The Sources panel

At the bottom left, **SOURCES** lists every camera network and how many cameras it loaded. A ● means it loaded; a ○ *unavailable* means that network couldn't be reached this time (the rest of the map still works).

---

## Coverage: which states are included

### Included out of the box (no setup)

| State | Cameras* | Live video? | Where the data comes from |
|---|---:|:---:|---|
| **California** | 3,624 | ✅ lots | Caltrans, loaded live from the state |
| **Washington** | 1,710 | snapshots | community dataset ([OpenTrafficCamMap](https://github.com/AidanWelch/OpenTrafficCamMap)) |
| **Ohio** | 1,166 | snapshots | community dataset |
| **New York** (NYC) | 976 | snapshots | NYC DOT, loaded live from the city |
| **Indiana** | 774 | snapshots | community dataset |
| **Arizona** | 678 | snapshots | community dataset |
| **Tennessee** | 674 | ✅ yes | community dataset |
| **Alabama** | 486 | snapshots | community dataset |
| **Hawaii** | 336 | ✅ some | community dataset |
| **Kentucky** | 246 | snapshots | community dataset |

\*From a recent run; counts vary slightly.

**About the community dataset:** OpenTrafficCamMap is a volunteer-maintained list. Most of its cameras work, but some states change their camera addresses over time, so a few dots may show **SIGNAL LOST** or **STREAM OFFLINE**. That's the camera's address being out of date, not your setup. California and NYC are always current because CamGrid loads them directly from the government sources each run.

### Not included yet

Other states (Texas, Florida, Georgia, Pennsylvania, and so on) run their own camera systems, and many need a free developer key. See the next section to add some of them yourself.

---

## Add more states (optional, free)

Several states run their traffic info on a "511" platform with a camera API. These need a **free developer key**, one per state. On first run, CamGrid creates a file called **`camgrid_keys.json`** next to the script:

```json
{
  "_readme": "Optional: paste free developer API keys ...",
  "GA": "",
  "FL": "",
  "WI": "",
  ...
}
```

To add a state:
1. Go to that state's 511 website (table below) and find the **Developers** or **API** page, usually linked in the site footer. Register for a free key.
2. Paste the key between the quotes for that state, e.g. `"GA": "abc123yourkey"`.
3. Save the file and restart CamGrid. The state appears in the map, the chips, and the Sources panel.

| Code | State | 511 website |
|---|---|---|
| `GA` | Georgia | 511ga.org |
| `FL` | Florida | fl511.com |
| `WI` | Wisconsin | 511wi.gov |
| `LA` | Louisiana | 511la.org |
| `NV` | Nevada | nvroads.com |
| `NY` | New York State (outside NYC) | 511ny.org |
| `ID` | Idaho | 511.idaho.gov |
| `UT` | Utah | udottraffic.utah.gov |
| `AK` | Alaska | 511.alaska.gov |
| `CT` | Connecticut | ctroads.org |

Many of these states stream live video too.

> 🔒 **Keep your keys private.** `camgrid_keys.json` is listed in `.gitignore`, so git won't upload it to GitHub. Don't paste your keys into an issue or a public file.

> ⚠️ The state key integrations are **experimental**. Some 511 sites use slightly different formats. If a state shows `--` in the terminal after you add its key, please open an issue with the message it printed.

---

## How it works

There's **no national traffic camera API**. Every state and city runs its own system. CamGrid's job is to pull them all together:

```
 NYC DOT ─────────────┐
 Caltrans (12 districts)┤      ┌──────────────────────────────┐      ┌──────────────────────┐
 OpenTrafficCamMap ───┼─────▶│  CamGrid_USA.py              │─────▶│  your browser        │
 State 511 APIs (keys)┘      │  local server 127.0.0.1:8778 │      │  map + feed viewer   │
                             │  • merge + de-duplicate      │◀─────│  /cams, /p?u=…       │
   camera image & video ◀────│  • cache everything          │      └──────────────────────┘
   servers (state DOTs)      │  • relay snapshots & video   │
                             └──────────────────────────────┘
```

**1. Gathering the cameras.** On startup, the script downloads every source's camera list in parallel. Each source has its own format, so the script translates them all into one simple shape: *latitude, longitude, name, state, road/area, snapshot link, video link, online status, source*.
- **NYC DOT** publishes a JSON list of ~980 cameras.
- **Caltrans** publishes one status file per district (12 districts), including each camera's latest-image link and live video stream.
- **OpenTrafficCamMap** is one big community-made JSON file with cameras from several more states.
- **511 states** (with your keys) answer an API request with their camera lists.

**2. Merging.** Some cameras show up in more than one source. If two different sources place a camera at the same spot (within ~10 meters), CamGrid keeps only one. Cameras from the *same* source that share a pole but point different directions are all kept.

**3. Caching.** Every list is saved in a **`camgrid_cache/`** folder. If a source is down later, CamGrid starts from the saved copy (the terminal notes when it's using the cache).

**4. Snapshots vs. video.**
- **Snapshot cameras:** the camera's link always holds its **latest still photo**, overwritten every few seconds. The viewer re-downloads it about every 1.5 seconds and **crossfades** between frames so it looks smooth.
- **Video cameras** use **HLS**, the streaming format most live video on the web uses. An HLS stream is a small text *playlist* (`.m3u8`) listing short video *chunks* a few seconds long, and the playlist keeps updating as new chunks are recorded. The browser plays it with [hls.js](https://github.com/video-dev/hls.js).

**5. The relay.** Your browser never connects to the state servers directly; everything goes through your local CamGrid server at `/p?u=…`:
- It avoids the browser blocking cross-site requests (**CORS**).
- It reuses open connections to each camera server, which is faster.
- For video, CamGrid **rewrites each HLS playlist** so every chunk it lists also goes through the relay.
- **Safety:** the relay only forwards to servers that appear in the loaded camera lists. Anything else gets refused, so it can't be used to reach arbitrary websites.

**6. The map** is drawn with [Leaflet](https://leafletjs.com/) on Esri's dark basemap. All 10,000+ dots are drawn on one HTML canvas so it stays fast.

**Peek at the data yourself:** while CamGrid is running, open **http://127.0.0.1:8778/cams** to see the merged camera list and source report it built.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized | Install Python from python.org with **"Add python.exe to PATH"** checked, or try `py CamGrid_USA.py`. On Mac, use `python3`. |
| "Port 8778 is busy" | CamGrid is already running in another window. Use that one, or close it first. |
| First launch is slow | Normal: it's downloading every state's camera list (~20 s). Later launches use the cache. |
| A camera says **SIGNAL LOST** / **STREAM OFFLINE** | That camera is offline, or its address in the community dataset is out of date. Try another dot. |
| Video stays black | Some streams take a few seconds to start. If the camera also has snapshots, CamGrid falls back to them automatically. |
| A source shows `○ unavailable` | That network couldn't be reached right now. Everything else still works; try again later. |
| The map background is blank | Check your internet connection. The map tiles come from Esri, with OpenStreetMap as backup. |

---

## Credits & responsible use

- **Camera feeds:** public traffic cameras operated by state and city transportation departments, including [NYC DOT](https://www.nyc.gov/html/dot/html/motorist/atis.shtml), [Caltrans](https://cwwp2.dot.ca.gov/), and the DOTs of the other listed states.
- **Community camera dataset:** [OpenTrafficCamMap](https://github.com/AidanWelch/OpenTrafficCamMap)
- **Map:** [Leaflet](https://leafletjs.com/) · basemap tiles © Esri (fallback © OpenStreetMap contributors)
- **Video playback:** [hls.js](https://github.com/video-dev/hls.js)

These cameras are public feeds that agencies publish so people can check road conditions. CamGrid only displays what they already make public. It doesn't record anything and doesn't access anything private.

Please be considerate of these public servers: CamGrid caches camera lists and keeps refresh rates modest by default, so please don't crank them up across hundreds of feeds.

CamGrid is an independent personal project and is **not affiliated with or endorsed by** any of the agencies above.

Also see **[CamGrid // NYC](https://github.com/apop274/NYC-CamGrid)**, the original New York City version.

## License

[MIT](LICENSE) © 2026 Alex Popov
