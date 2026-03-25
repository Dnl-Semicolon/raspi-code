#!/usr/bin/env python3
import subprocess
import time
import pyautogui

def main():
    # Wait for desktop to load
    time.sleep(10)
    
    # Open Chrome
    subprocess.Popen(['chromium-browser'])
    
    # Wait for Chrome to open
    time.sleep(5)
    
    # Type "hello" and press Enter
    pyautogui.write('hello')
    pyautogui.press('enter')

if __name__ == "__main__":
    main()