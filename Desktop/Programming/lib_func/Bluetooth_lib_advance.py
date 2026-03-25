import pygame, os, time, threading
from collections import deque

pygame.mixer.init()
AUDIO_DIR = os.path.join(os.path.dirname(__file__), "/home/mobius/Desktop/Programming/lib_audio")

current_song = None
paused = False
queue = deque()
playlist = []
loop_mode = False  # False=no loop, True=loop current
loop_playlist = False
current_index = 0
playing_thread = None
stop_flag = False


def play_audio(filename, volume=1.0):
    """Play a specific MP3 file."""
    global current_song, paused, stop_flag
    file_path = os.path.join(AUDIO_DIR, filename)
    
    if not os.path.exists(file_path):
        print(f"[ERROR] File not found: {filename}")
        return
    
    pygame.mixer.music.load(file_path)
    pygame.mixer.music.set_volume(volume)
    pygame.mixer.music.play()
    current_song, paused, stop_flag = filename, False, False
    print(f"[INFO] Now playing: {filename}")
    
    _monitor_playback()


def stop_audio():
    """Stop current playback."""
    global current_song, paused, stop_flag
    pygame.mixer.music.stop()
    stop_flag = True
    print("[INFO] Playback stopped.")
    current_song, paused = None, False


def pause_audio():
    """Pause playback."""
    global paused
    if pygame.mixer.music.get_busy():
        pygame.mixer.music.pause()
        paused = True
        print("[INFO] Playback paused.")


def resume_audio():
    """Resume playback."""
    global paused
    if paused:
        pygame.mixer.music.unpause()
        paused = False
        print("[INFO] Playback resumed.")


def set_volume(level):
    """Set volume (0.0 = mute, 1.0 = max)."""
    pygame.mixer.music.set_volume(level)
    print(f"[INFO] Volume set to {int(level*100)}%")

def add_to_queue(filename):
    """Add song to play queue."""
    queue.append(filename)
    print(f"[INFO] Added to queue: {filename}")

def create_playlist(songs):
    """Create playlist from list of songs."""
    global playlist, current_index
    playlist = songs.copy()
    current_index = 0
    print(f"[INFO] Playlist created with {len(playlist)} songs")

def play_playlist(volume=1.0):
    """Play current playlist."""
    global playing_thread
    if not playlist:
        print("[ERROR] Playlist is empty")
        return
    playing_thread = threading.Thread(target=_play_playlist_thread, args=(volume,))
    playing_thread.start()

def next_song():
    """Skip to next song in playlist."""
    global current_index
    if playlist and current_index < len(playlist) - 1:
        current_index += 1
        pygame.mixer.music.stop()
        print(f"[INFO] Skipping to next song")

def previous_song():
    """Go to previous song in playlist."""
    global current_index
    if playlist and current_index > 0:
        current_index -= 1
        pygame.mixer.music.stop()
        print(f"[INFO] Going to previous song")

def set_loop(loop_current=False, loop_all=False):
    """Set loop mode."""
    global loop_mode, loop_playlist
    loop_mode = loop_current
    loop_playlist = loop_all
    mode = "current song" if loop_current else "playlist" if loop_all else "off"
    print(f"[INFO] Loop mode: {mode}")

def get_playlist():
    """Get current playlist."""
    return playlist.copy()

def get_queue():
    """Get current queue."""
    return list(queue)

def clear_queue():
    """Clear the queue."""
    queue.clear()
    print("[INFO] Queue cleared")

def _monitor_playback():
    """Monitor current song playback."""
    while pygame.mixer.music.get_busy() and not paused and not stop_flag:
        time.sleep(0.1)
    
    if not stop_flag and not paused:
        if loop_mode:
            play_audio(current_song, pygame.mixer.music.get_volume())
        elif queue:
            next_file = queue.popleft()
            play_audio(next_file, pygame.mixer.music.get_volume())

def _play_playlist_thread(volume):
    """Thread function to play playlist."""
    global current_index, stop_flag
    
    while current_index < len(playlist) and not stop_flag:
        file_path = os.path.join(AUDIO_DIR, playlist[current_index])
        
        if not os.path.exists(file_path):
            print(f"[ERROR] File not found: {playlist[current_index]}")
            current_index += 1
            continue
        
        pygame.mixer.music.load(file_path)
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play()
        global current_song, paused
        current_song, paused = playlist[current_index], False
        print(f"[INFO] Now playing: {playlist[current_index]} ({current_index + 1}/{len(playlist)})")
        
        while pygame.mixer.music.get_busy() and not stop_flag:
            if not paused:
                time.sleep(0.1)
            else:
                time.sleep(0.1)
        
        if stop_flag:
            break
            
        if loop_mode:
            continue
        
        current_index += 1
        
        if current_index >= len(playlist) and loop_playlist:
            current_index = 0
