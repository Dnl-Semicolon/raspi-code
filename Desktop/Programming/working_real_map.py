#!/usr/bin/env python3
"""
Working Real Map System - Uses OpenStreetMap (no API key needed).
"""

import json
import time
import math
import numpy as np
import subprocess
import threading
import webbrowser
import http.server
import socketserver
import warnings
warnings.filterwarnings('ignore')

class WorkingRealMap:
    def __init__(self):
        self.wifi_aps = {}
        self.current_position = [0.0, 0.0]
        self.gps_position = [0.0, 0.0]
        self.base_gps = [0.0, 0.0]
        self.last_method = 'unknown'
        
    def get_gps_location(self):
        """Get GPS using IP geolocation"""
        try:
            import urllib.request
            response = urllib.request.urlopen('http://ipapi.co/json/', timeout=5)
            data = json.loads(response.read().decode())
            if 'latitude' in data and 'longitude' in data:
                return [float(data['latitude']), float(data['longitude'])]
        except:
            pass
        return [13.7563, 100.5018]

    def scan_wifi(self):
        """WiFi scan"""
        try:
            result = subprocess.run(['sudo', 'iwlist', 'wlan0', 'scan'], 
                                  capture_output=True, text=True, timeout=8)
            if result.returncode != 0:
                result = subprocess.run(['iwlist', 'wlan0', 'scan'], 
                                      capture_output=True, text=True, timeout=8)
            
            networks = {}
            current_cell = None
            
            for line in result.stdout.split('\n'):
                line = line.strip()
                if 'Cell' in line and 'Address:' in line:
                    bssid = line.split('Address:')[1].strip()
                    current_cell = bssid
                    networks[current_cell] = {'bssid': bssid, 'rssi': -100, 'ssid': 'Hidden'}
                elif current_cell and 'ESSID:' in line:
                    ssid = line.split('ESSID:')[1].strip().strip('"')
                    if ssid and ssid != '""':
                        networks[current_cell]['ssid'] = ssid
                elif current_cell and 'Signal level=' in line:
                    try:
                        rssi_str = line.split('Signal level=')[1].split('dBm')[0].strip()
                        networks[current_cell]['rssi'] = int(float(rssi_str))
                    except:
                        pass
            
            return networks
        except:
            return {}

    def auto_configure_aps(self, wifi_data):
        """Auto-configure APs"""
        sorted_aps = sorted(wifi_data.items(), key=lambda x: x[1]['rssi'], reverse=True)
        positions = [[0, 0], [30, 0], [60, 0], [0, 30], [30, 30], [60, 30], [15, 15], [45, 15]]
        
        for i, (bssid, data) in enumerate(sorted_aps[:8]):
            self.wifi_aps[bssid] = {
                'position': positions[i],
                'ssid': data.get('ssid', 'Unknown')
            }

    def calculate_position(self, wifi_data):
        """Calculate indoor position"""
        positions = []
        distances = []
        
        for bssid, data in wifi_data.items():
            if bssid in self.wifi_aps:
                ap_info = self.wifi_aps[bssid]
                ratio = (-30 - data['rssi']) / 20.0
                distance = max(0.5, min(math.pow(10, ratio), 100.0))
                positions.append(ap_info['position'])
                distances.append(distance)
        
        if len(positions) >= 3:
            try:
                A = []
                b = []
                for i in range(1, min(len(positions), 6)):
                    x1, y1 = positions[0]
                    x2, y2 = positions[i]
                    r1, r2 = distances[0], distances[i]
                    A.append([2*(x2-x1), 2*(y2-y1)])
                    b.append([r1**2 - r2**2 - x1**2 + x2**2 - y1**2 + y2**2])
                
                A = np.array(A)
                b = np.array(b)
                position = np.linalg.lstsq(A, b, rcond=None)[0]
                x, y = float(position[0]), float(position[1])
                
                if abs(x) < 200 and abs(y) < 200:
                    return [x, y], 'wifi_trilateration'
            except:
                pass
        
        return None, None

    def indoor_to_gps(self, indoor_pos):
        """Convert indoor meters to GPS coordinates"""
        if not indoor_pos or not self.base_gps:
            return self.base_gps
        
        lat_offset = indoor_pos[1] / 111320.0
        lon_offset = indoor_pos[0] / (111320.0 * math.cos(math.radians(self.base_gps[0])))
        
        return [self.base_gps[0] + lat_offset, self.base_gps[1] + lon_offset]

    def create_working_map(self):
        """Create working real map using OpenStreetMap"""
        html = '''<!DOCTYPE html>
<html>
<head>
    <title>🌍 Real GPS Map + Indoor Positioning</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <style>
        body { margin: 0; font-family: Arial, sans-serif; }
        #map { height: 100vh; width: 100%; }
        .info { position: fixed; top: 10px; left: 10px; background: rgba(0,0,0,0.85); color: white; padding: 15px; border-radius: 10px; z-index: 1000; }
        .info h3 { margin: 0 0 10px 0; color: #4285f4; }
        .coord { font-family: monospace; font-size: 12px; margin: 5px 0; }
        .gps { color: #34a853; }
        .indoor { color: #ea4335; }
        .status { margin-top: 10px; padding: 5px 10px; border-radius: 5px; font-weight: bold; }
        .online { background: rgba(52, 168, 83, 0.2); color: #34a853; }
        .controls { position: fixed; bottom: 10px; right: 10px; }
        .btn { background: #4285f4; color: white; border: none; padding: 10px 15px; margin: 5px; border-radius: 5px; cursor: pointer; }
    </style>
</head>
<body>
    <div id="map"></div>
    
    <div class="info">
        <h3>🌍 Real GPS + Indoor WiFi</h3>
        <div class="coord gps">📍 GPS: <span id="gps-pos">Getting location...</span></div>
        <div class="coord indoor">🏢 Indoor: <span id="indoor-pos">Calculating...</span></div>
        <div class="coord">🔧 Method: <span id="method">-</span></div>
        <div class="coord">📡 APs: <span id="aps">0</span></div>
        <div id="status" class="status online">🟢 Live GPS + WiFi</div>
    </div>
    
    <div class="controls">
        <button class="btn" onclick="centerGPS()">🌍 GPS Location</button>
        <button class="btn" onclick="centerIndoor()">🏢 Indoor Position</button>
        <button class="btn" onclick="toggleSatellite()">🛰️ Satellite View</button>
    </div>

    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
        let map;
        let gpsMarker;
        let indoorMarker;
        let buildingCircle;
        let pathPolyline;
        let pathCoords = [];
        let isSatellite = false;
        
        // Initialize map
        function initMap() {
            // Default center (will be updated with real GPS)
            const defaultLat = 13.7563;
            const defaultLng = 100.5018;
            
            map = L.map('map').setView([defaultLat, defaultLng], 18);
            
            // Add OpenStreetMap tiles
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '© OpenStreetMap contributors'
            }).addTo(map);
            
            // GPS marker (blue)
            gpsMarker = L.circleMarker([defaultLat, defaultLng], {
                color: 'white',
                fillColor: '#4285f4',
                fillOpacity: 1,
                radius: 10,
                weight: 2
            }).addTo(map).bindPopup('GPS Location');
            
            // Indoor marker (red)
            indoorMarker = L.circleMarker([defaultLat, defaultLng], {
                color: 'white',
                fillColor: '#ea4335',
                fillOpacity: 1,
                radius: 8,
                weight: 2
            }).addTo(map).bindPopup('Indoor Position');
            
            // Building area circle
            buildingCircle = L.circle([defaultLat, defaultLng], {
                color: '#4285f4',
                fillColor: '#4285f4',
                fillOpacity: 0.1,
                radius: 50
            }).addTo(map);
            
            // Path polyline
            pathPolyline = L.polyline([], {
                color: '#ea4335',
                weight: 3,
                opacity: 0.8
            }).addTo(map);
            
            // Start updating data
            updateData();
        }
        
        function updateData() {
            fetch('/data')
                .then(response => response.json())
                .then(data => {
                    // Update GPS position
                    if (data.gps_position) {
                        const gpsLat = data.gps_position[0];
                        const gpsLng = data.gps_position[1];
                        
                        gpsMarker.setLatLng([gpsLat, gpsLng]);
                        buildingCircle.setLatLng([gpsLat, gpsLng]);
                        
                        document.getElementById('gps-pos').textContent = 
                            `(${gpsLat.toFixed(6)}, ${gpsLng.toFixed(6)})`;
                    }
                    
                    // Update indoor position
                    if (data.indoor_gps) {
                        const indoorLat = data.indoor_gps[0];
                        const indoorLng = data.indoor_gps[1];
                        
                        indoorMarker.setLatLng([indoorLat, indoorLng]);
                        
                        // Add to path
                        pathCoords.push([indoorLat, indoorLng]);
                        if (pathCoords.length > 50) {
                            pathCoords.shift();
                        }
                        pathPolyline.setLatLngs(pathCoords);
                        
                        document.getElementById('indoor-pos').textContent = 
                            `(${data.indoor_position[0].toFixed(1)}, ${data.indoor_position[1].toFixed(1)})m`;
                    }
                    
                    // Update info
                    document.getElementById('method').textContent = data.method || '-';
                    document.getElementById('aps').textContent = data.ap_count || 0;
                    document.getElementById('status').className = 'status online';
                    document.getElementById('status').innerHTML = '🟢 Live GPS + WiFi';
                })
                .catch(error => {
                    document.getElementById('status').className = 'status offline';
                    document.getElementById('status').innerHTML = '🔴 Connection Lost';
                    console.error('Update error:', error);
                });
        }
        
        function centerGPS() {
            if (gpsMarker) {
                map.setView(gpsMarker.getLatLng(), 18);
            }
        }
        
        function centerIndoor() {
            if (indoorMarker) {
                map.setView(indoorMarker.getLatLng(), 20);
            }
        }
        
        function toggleSatellite() {
            // Remove current tile layer
            map.eachLayer(function(layer) {
                if (layer instanceof L.TileLayer) {
                    map.removeLayer(layer);
                }
            });
            
            isSatellite = !isSatellite;
            
            if (isSatellite) {
                // Add satellite imagery
                L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
                    attribution: '© Esri'
                }).addTo(map);
            } else {
                // Add street map
                L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                    attribution: '© OpenStreetMap contributors'
                }).addTo(map);
            }
        }
        
        // Auto-update every 3 seconds
        setInterval(updateData, 3000);
        
        // Initialize when page loads
        document.addEventListener('DOMContentLoaded', initMap);
    </script>
</body>
</html>'''
        
        with open('working_map.html', 'w') as f:
            f.write(html)

    def run(self):
        """Run the working GPS map system"""
        print("🌍 WORKING REAL GPS MAP SYSTEM")
        print("🗺️ Uses OpenStreetMap (no API key needed)")
        print("=" * 50)
        
        # Get GPS
        print("🛰️ Getting GPS location...")
        self.base_gps = self.get_gps_location()
        self.gps_position = self.base_gps.copy()
        print(f"   📍 GPS: {self.base_gps[0]:.6f}, {self.base_gps[1]:.6f}")
        
        # Setup WiFi
        print("📡 Setting up WiFi positioning...")
        wifi_data = self.scan_wifi()
        self.auto_configure_aps(wifi_data)
        print(f"   Found {len(wifi_data)} networks, configured {len(self.wifi_aps)} APs")
        
        # Create map
        print("🗺️ Creating working real map...")
        self.create_working_map()
        print("   ✅ Map created: working_map.html")
        
        # Start server
        class Handler(http.server.SimpleHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/data':
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    
                    system = self.server.system
                    data = {
                        'gps_position': system.gps_position,
                        'indoor_position': system.current_position,
                        'indoor_gps': system.indoor_to_gps(system.current_position),
                        'method': system.last_method,
                        'ap_count': len(system.wifi_aps)
                    }
                    
                    self.wfile.write(json.dumps(data).encode())
                else:
                    super().do_GET()
        
        print("🌐 Starting server...")
        try:
            with socketserver.TCPServer(("", 8082), Handler) as httpd:
                httpd.system = self
                
                server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                server_thread.start()
                
                print("   ✅ Server: http://localhost:8082")
                
                print("🚀 Opening working real map...")
                webbrowser.open('http://localhost:8082/working_map.html')
                
                print("\n🌍 WORKING REAL MAP FEATURES:")
                print("   🗺️ Real OpenStreetMap with actual streets & buildings")
                print("   🔵 Blue dot = Your GPS location")
                print("   🔴 Red dot = Your indoor WiFi position")
                print("   🔵 Blue circle = Building area (50m radius)")
                print("   🔴 Red line = Your movement path")
                print("   🛰️ Satellite view toggle available")
                
                print(f"\n🌐 WORKING MAP: http://localhost:8082/working_map.html")
                print("🔴 Press Ctrl+C to stop")
                
                try:
                    while True:
                        wifi_data = self.scan_wifi()
                        if wifi_data:
                            pos, method = self.calculate_position(wifi_data)
                            if pos:
                                self.current_position = pos
                                self.last_method = method
                                
                                aps = sum(1 for bssid in wifi_data.keys() if bssid in self.wifi_aps)
                                print(f"🌍 GPS: ({self.gps_position[0]:.6f}, {self.gps_position[1]:.6f}) | "
                                      f"🏢 Indoor: ({pos[0]:.1f}, {pos[1]:.1f})m | {aps} APs")
                        
                        time.sleep(3)
                        
                except KeyboardInterrupt:
                    print("\n🛑 Stopping...")
                    httpd.shutdown()
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        print("✅ Stopped")

def main():
    print("🌍 WORKING REAL GPS MAP SYSTEM")
    print("🗺️ Fixed version using OpenStreetMap")
    print("=" * 50)
    
    try:
        system = WorkingRealMap()
        system.run()
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()