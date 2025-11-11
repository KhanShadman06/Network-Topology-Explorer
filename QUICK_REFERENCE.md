# Network Topology Explorer - Quick Reference Guide

## 🌐 Access Points

- **Frontend Interface**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 🎯 Main Features

### 📊 Dashboard
**What it shows:** Overview of your entire network
- Total devices count
- Active connections
- Online/offline devices
- Device distribution charts
- Quick action buttons

**What you can do:**
- View network statistics at a glance
- Click quick action cards to navigate
- See visual charts of device types and status

---

### 💻 Devices Page
**What it shows:** All your network equipment in a visual grid

**How to Add a Device:**
1. Click the blue "+ Add Device" button (top right)
2. Fill in the form:
   - **Hostname** (Required) - e.g., "core-router-1"
   - **IP Address** (Required) - e.g., "192.168.1.1"
   - **Device Type** - Choose from dropdown: Router, Switch, Firewall, Server, Access Point
   - **Vendor** (Optional) - e.g., "Cisco", "Juniper"
   - **Model** (Optional) - e.g., "ASR9000"
   - **Location** (Optional) - e.g., "Data Center A"
3. Click "Add Device" button
4. See success notification!

**How to Edit a Device:**
1. Find the device card in the grid
2. Click the pencil (✏️) icon on the card
3. Update any fields in the form
4. Click "Update Device"

**How to Delete a Device:**
1. Find the device card
2. Click the trash (🗑️) icon
3. Confirm deletion in the popup

**How to Search:**
- Type in the search bar at the top
- Search by hostname, IP address, or device type
- Results filter instantly as you type

---

### 🗺️ Topology Page
**What it shows:** Interactive visual map of your network

**How to Use:**

**Moving Devices:**
- Click and drag any device node to move it

**Zooming:**
- Scroll mouse wheel up = Zoom in
- Scroll mouse wheel down = Zoom out
- Or use the + / - buttons in the controls

**Panning:**
- Click and drag the empty background to move around

**Changing Layout:**
- Click "Circle" button = Circular layout
- Click "Grid" button = Grid layout

**Refreshing Data:**
- Click "Refresh" button to reload latest network data
- Auto-refreshes every 30 seconds

**Understanding the Map:**
- **Colored boxes** = Different device types (see legend)
- **Green lines** (animated) = Active connections
- **Gray lines** = Inactive connections
- **Stats panel** = Shows device and connection counts

---

### ⚙️ Settings Page
**What it shows:** System configuration options

**Sections:**
- **Database**: View connection status
- **Notifications**: Toggle alerts on/off
- **Security**: Authentication and session settings
- **Discovery**: Network scanning preferences

**How to Change Settings:**
1. Modify any options
2. Click "Save All Settings" button at bottom

---

## 🧭 Navigation

**Sidebar Menu:**
- Click any menu item to navigate
- **Dashboard** = Home page with overview
- **Topology** = Visual network map
- **Devices** = Manage equipment
- **Settings** = Configure system

**Collapse Sidebar:**
- Click the X button at top to collapse
- Click the menu (☰) button to expand

**Get Help:**
- Click "Help & Tips" button at bottom of sidebar
- Read comprehensive guide for each feature

---

## 💡 Tips & Tricks

### Visual Indicators
- 🟢 **Green badge** = Device is active/online
- 🔴 **Red badge** = Device has error
- ⚪ **Gray badge** = Status unknown
- 🔵 **Blue buttons** = Primary actions (Add, Save)
- 🔴 **Red icons** = Delete actions

### Tooltips
- **Hover over any icon or button** to see what it does
- All actions have helpful descriptions

### Forms
- **Red asterisk (*)** = Required field
- **Placeholder text** = Shows example format
- **Helper text below inputs** = Explains what to enter

### Notifications
- **Green toast** = Success (Device added, saved, etc.)
- **Red toast** = Error (Failed to save, delete, etc.)
- Appears at top-right corner

### Empty States
- If no devices exist, you'll see a helpful message
- Click "Add Your First Device" button to get started

---

## 🚀 Common Tasks

### Task: Add Your First Device
1. Go to Devices page (click "Devices" in sidebar)
2. Click "+ Add Device" button
3. Enter hostname and IP address
4. Select device type from dropdown
5. Click "Add Device"
6. Device appears in the grid!

### Task: View Network Topology
1. Add at least one device (see above)
2. Click "Topology" in sidebar
3. See your device on the interactive map
4. Drag it around to organize layout

### Task: Search for a Device
1. Go to Devices page
2. Type in the search bar (hostname, IP, or type)
3. Grid filters automatically

### Task: Check System Status
1. Look at top-right header
2. Green "System Online" indicator = Everything working
3. Or visit Dashboard to see detailed stats

---

## 🔧 Troubleshooting

**Problem: Page won't load**
- Check if frontend is running: http://localhost:3000
- Check if backend is running: http://localhost:8000/health

**Problem: Can't add device**
- Make sure hostname and IP address are filled in
- Check that IP address format is correct (e.g., 192.168.1.1)
- Look for error message in red toast notification

**Problem: Topology is empty**
- You need to add devices first
- Go to Devices page and add at least one device
- Return to Topology to see it on the map

**Problem: Search not working**
- Make sure you're on the Devices page
- Search is case-insensitive
- Try searching by IP address or device type

---

## 📞 Need More Help?

1. **Click "Help & Tips"** button in the sidebar
2. **Hover over buttons** to see tooltips
3. **Read the info boxes** with blue background and lightbulb icons
4. **Check the tips sections** at the bottom of Topology page

---

## ✨ Remember

- **Everything is labeled** - buttons say what they do
- **Everything has tooltips** - hover to learn more
- **Forms have examples** - placeholders show the format
- **Empty states guide you** - tells you what to do next
- **Colors have meaning** - green=good, red=error, blue=action

**Just click around and explore - it's designed to be intuitive!** 😊
