# 🧪 Complete Testing Guide - Network Topology Explorer

## Quick Start - Add Test Data

### Step 1: Make the script executable and run it
```bash
cd "/home/jim/Downloads/kendroo/Ongoing Projects/Network Topology Explorer"
chmod +x populate_test_data.sh
./populate_test_data.sh
```

This will create **16 test devices** and **13 connections** representing a realistic ISP network:
- 4 Routers (Cisco, Juniper)
- 4 Switches (Cisco, Arista)
- 2 Firewalls (Palo Alto)
- 3 Servers (Dell, HP)
- 3 Access Points (Ubiquiti, Cisco)

---

## 🎯 Full System Testing Guide

### 1. Dashboard Testing (http://localhost:3000)

**What to Check:**
- [ ] Welcome banner appears with blue background
- [ ] Stat cards show correct numbers:
  - Total Devices: 16+
  - Connections: 13+
  - Online Devices count
  - Issues count
- [ ] Bar chart displays device types (router, switch, firewall, etc.)
- [ ] Pie chart shows device status distribution
- [ ] Quick action cards are clickable

**How to Test:**
1. Open http://localhost:3000
2. Verify all stats match the data you added
3. Hover over chart elements (should show tooltips)
4. Click on any quick action card (should navigate to that page)

---

### 2. Devices Page Testing (http://localhost:3000/devices)

**What to Check:**
- [ ] All 16 test devices appear in a grid
- [ ] Each device card shows:
  - Device icon (different for router/switch/firewall/server/ap)
  - Hostname
  - IP address
  - Vendor and model
  - Location
  - Status badge (green for active)
- [ ] Search functionality works
- [ ] Edit and delete buttons are visible on each card

**How to Test:**

#### A. Search Functionality
1. Click in the search bar
2. Type "router" → Should show only 4 router devices
3. Clear and type "10.0.10" → Should show switches with IPs starting with 10.0.10
4. Clear and type "Cisco" → Should show all Cisco devices

#### B. Add New Device
1. Click the blue "+ Add Device" button
2. Fill in the form:
   - Hostname: `test-device-01`
   - IP Address: `192.168.1.100`
   - Device Type: Select "router" from dropdown
   - Vendor: `Mikrotik`
   - Model: `CCR1036`
   - Location: `Test Lab`
3. Click "Add Device"
4. Should see success notification "Device added successfully! 🎉"
5. New device should appear in the grid

#### C. Edit Device
1. Find any device card (e.g., "core-router-01")
2. Click the pencil (✏️) icon
3. Change the location to "Updated Location"
4. Click "Update Device"
5. Should see "Device updated successfully! ✅"
6. Verify the location changed on the card

#### D. Delete Device
1. Find your test device "test-device-01"
2. Click the trash (🗑️) icon
3. Confirm deletion in the popup
4. Should see "Device deleted successfully! 🗑️"
5. Device should disappear from the grid

---

### 3. Topology Page Testing (http://localhost:3000/topology)

**What to Check:**
- [ ] Visual network map loads
- [ ] All 16 devices appear as colored nodes
- [ ] Connections appear as lines between nodes
- [ ] Device types have different colors (router=blue, switch=green, etc.)
- [ ] Legend shows device type colors
- [ ] Stats panel shows device and connection counts
- [ ] Controls are visible (zoom, refresh, layout toggle)

**How to Test:**

#### A. Interactive Node Manipulation
1. Click and drag any device node
   - Node should move to where you drag it
2. Try dragging multiple devices to organize the layout
3. Positions should stay where you put them

#### B. Zoom and Pan
1. Scroll mouse wheel UP → Should zoom in
2. Scroll mouse wheel DOWN → Should zoom out
3. Click and drag the background (not a node) → Should pan the view
4. All nodes should move together when panning

#### C. Layout Toggle
1. Click the "Circle/Grid" button in the control panel
2. Layout should change (circular → grid or vice versa)
3. Click again to toggle back

#### D. Refresh Data
1. Click the "Refresh" button
2. Should reload topology data from server
3. Any new devices/connections should appear

#### E. Connection Visualization
1. Look for lines between nodes
2. Green animated lines = active connections
3. Gray lines = inactive connections
4. Hover near a connection line to see details

#### F. Fit View
1. Zoom in very close to a node
2. Click the square icon (⊡) in the controls
3. Should zoom out to show all nodes

---

### 4. Settings Page Testing (http://localhost:3000/settings)

**What to Check:**
- [ ] Database section shows connection status
- [ ] Notification toggles are functional
- [ ] Security settings are visible
- [ ] Discovery settings can be configured

**How to Test:**
1. Navigate to Settings page
2. Toggle notification switches ON/OFF
3. Change dropdown values
4. Verify the "Save All Settings" button is visible

---

### 5. Navigation Testing

**What to Check:**
- [ ] Sidebar is visible with blue gradient
- [ ] All menu items are clickable
- [ ] Active page is highlighted in blue
- [ ] Sidebar can be collapsed/expanded
- [ ] "Help & Tips" button opens a modal

**How to Test:**

#### A. Navigation
1. Click "Dashboard" → Should go to /
2. Click "Topology" → Should go to /topology
3. Click "Devices" → Should go to /devices
4. Click "Settings" → Should go to /settings

#### B. Sidebar Collapse
1. Click the X button at top of sidebar
2. Sidebar should collapse to icons only
3. Click the menu (☰) button
4. Sidebar should expand again

#### C. Help Modal
1. Click "Help & Tips" button at bottom of sidebar
2. Modal should open with comprehensive guide
3. Read through the sections
4. Click the X to close it

---

### 6. Responsive Design Testing

**What to Check:**
- [ ] Layout adapts to window size
- [ ] Sidebar collapses on narrow screens
- [ ] Cards stack vertically on mobile
- [ ] Forms remain usable on small screens

**How to Test:**
1. Resize browser window to narrow width
2. Verify sidebar auto-collapses
3. Verify device cards stack in single column
4. Make browser window wide again
5. Layout should return to grid view

---

### 7. Backend API Testing

**Test Endpoints Directly:**

```bash
# 1. Check health
curl http://localhost:8000/health

# Expected: {"status":"healthy","version":"1.0.0"}

# 2. Check readiness
curl http://localhost:8000/health/ready

# Expected: {"status":"ready","database":"connected","redis":"connected"}

# 3. List all devices
curl http://localhost:8000/api/v1/devices/ | python3 -m json.tool | head -30

# Expected: JSON with devices array

# 4. Get topology
curl http://localhost:8000/api/v1/topology/ | python3 -m json.tool

# Expected: JSON with devices, connections, and metadata

# 5. View API documentation
# Open in browser: http://localhost:8000/docs
```

---

## 🎨 Visual Verification Checklist

### Colors & Styling
- [ ] Sidebar has blue gradient background
- [ ] Navigation items have icons (Dashboard, Topology, Devices, Settings)
- [ ] Device cards have white background with shadows
- [ ] Stat cards on dashboard are colorful (blue, green, yellow, red)
- [ ] Status badges are color-coded (green=active, red=error)
- [ ] Buttons have hover effects (change color on hover)
- [ ] Forms have proper spacing and labels

### Typography
- [ ] Headings are bold and prominent
- [ ] Body text is readable
- [ ] Helper text is smaller and gray
- [ ] Placeholders in form fields show examples

### Interactions
- [ ] Buttons show cursor pointer on hover
- [ ] Cards have subtle hover effects (shadow increase)
- [ ] Form inputs highlight on focus (blue border)
- [ ] Toast notifications appear on actions
- [ ] Loading spinners appear during data fetch

---

## 🐛 Troubleshooting

### If devices don't appear:
```bash
# Check if backend is running
curl http://localhost:8000/health

# Check if devices were added
curl http://localhost:8000/api/v1/devices/ | python3 -m json.tool
```

### If topology is empty:
```bash
# Check topology endpoint
curl http://localhost:8000/api/v1/topology/ | python3 -m json.tool
```

### If frontend doesn't load styles:
1. Hard refresh: Ctrl + Shift + R
2. Clear browser cache
3. Check browser console (F12) for errors
4. Restart frontend: 
   ```bash
   cd frontend
   npm run dev
   ```

### If test script fails:
1. Make sure backend is running: `docker compose ps`
2. Check backend logs: `docker compose logs backend`
3. Verify API is accessible: `curl http://localhost:8000/health`

---

## 📊 Expected Results Summary

After running the test script and completing all tests:

**Dashboard:**
- Total Devices: 16 or more
- Multiple device types shown in charts
- All stats displaying correctly

**Devices Page:**
- 16+ device cards in a grid
- Search filters devices instantly
- Can add, edit, and delete devices

**Topology:**
- Visual map with 16 colored nodes
- 13+ connecting lines
- Interactive (drag, zoom, pan)
- Layout toggles work

**All Pages:**
- Beautiful, styled interface
- Smooth animations
- Responsive to window size
- No console errors

---

## ✅ Success Criteria

Your system is working correctly if:

1. ✓ All 16 test devices appear in Devices page
2. ✓ Dashboard shows correct statistics with charts
3. ✓ Topology map displays all nodes and connections
4. ✓ You can add/edit/delete devices via the UI
5. ✓ Search and filters work
6. ✓ Navigation is smooth and intuitive
7. ✓ Interface is visually appealing with proper colors
8. ✓ No errors in browser console (F12)

---

## 🎓 Advanced Testing

### Test Concurrent Operations
1. Open two browser tabs with the app
2. Add a device in tab 1
3. Refresh tab 2 → Should see the new device

### Test Error Handling
1. Stop the backend: `docker compose stop backend`
2. Try to add a device → Should show error notification
3. Start backend: `docker compose start backend`
4. Try again → Should work

### Test Performance
1. Add 50+ devices using the API
2. Check if dashboard loads quickly
3. Verify topology still performs well

---

## 📞 Support

If you encounter issues:
1. Check browser console (F12) for errors
2. Check backend logs: `docker compose logs -f backend`
3. Verify all services running: `docker compose ps`
4. Try restarting: `docker compose restart`

---

Happy Testing! 🚀
