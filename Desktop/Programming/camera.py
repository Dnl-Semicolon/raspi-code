import subprocess
import time

# Start rpicam-hello (preview window)
print("Camera ON")
proc = subprocess.Popen(["rpicam-hello", "-t", "0"])  
# -t 0 = run indefinitely until stopped

time.sleep(10)  # Camera runs for 5 seconds

# Stop camera
print("Camera OFF")
proc.terminate()   # Gracefully stop
