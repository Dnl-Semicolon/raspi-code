import pygame, os, time

pygame.mixer.init()
AUDIO_DIR = os.path.join(os.path.dirname(__file__), "/home/hello/Desktop/Programming/lib_audio")

current_song = None
paused = False


def play_audio(filename, volume=1.0):
    """Play an MP3 file until it finishes (blocking)."""
    global current_song, paused
    file_path = os.path.join(AUDIO_DIR, filename)

    if not os.path.exists(file_path):
        print(f"[ERROR] File not found: {filename}")
        return

    pygame.mixer.music.load(file_path)
    pygame.mixer.music.set_volume(volume)
    pygame.mixer.music.play()
    current_song, paused = filename, False
    print(f"[INFO] Now playing: {filename}")

    # Block until song finishes or is stopped
    while pygame.mixer.music.get_busy() and not paused:
        time.sleep(0.1)


def stop_audio():
    """Stop current playback."""
    global current_song, paused
    pygame.mixer.music.stop()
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
