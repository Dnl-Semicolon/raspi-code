#!/bin/bash

# Make the Python script executable
chmod +x /home/mobius/Desktop/Programming/autostart.py

# Create autostart directory if it doesn't exist
mkdir -p ~/.config/autostart

# Create desktop entry for autostart
cat > ~/.config/autostart/chrome_hello.desktop << EOF
[Desktop Entry]
Type=Application
Name=Chrome Hello
Exec=/usr/bin/python3 /home/mobius/Desktop/Programming/autostart.py
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
EOF

echo "Autostart setup complete!"
echo "The script will run automatically on next boot."
echo "To test now, run: python3 /home/mobius/Desktop/Programming/autostart.py"