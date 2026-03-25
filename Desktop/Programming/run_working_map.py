#!/usr/bin/env python3
"""
🌍 WORKING REAL GPS MAP - ONE CLICK
Fixed version using OpenStreetMap (no API key needed).
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from working_real_map import WorkingRealMap

def main():
    print("🌍 WORKING REAL GPS MAP SYSTEM")
    print("🗺️ Uses real OpenStreetMap + GPS coordinates")
    print("🔧 Fixed version - no API key needed")
    print("=" * 60)
    print("🚀 Starting real map with GPS + indoor positioning...")
    print("📍 Real map will open in your browser")
    print("🛰️ Satellite view available")
    print("⚡ Real-time updates every 3 seconds")
    print("=" * 60)
    
    try:
        system = WorkingRealMap()
        system.run()
    except KeyboardInterrupt:
        print("\n👋 Real map system stopped!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("💡 Try running with: sudo python3 run_working_map.py")

if __name__ == "__main__":
    main()