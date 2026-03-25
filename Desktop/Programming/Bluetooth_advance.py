from lib_func.Bluetooth_lib_advance import (
    play_audio, stop_audio, pause_audio, resume_audio, set_volume,
    add_to_queue, create_playlist, play_playlist, next_song, previous_song,
    set_loop, get_playlist, get_queue, clear_queue
)
import time

# Set volume
audio_volume = 0.1
set_volume(audio_volume)

# Example 1: Play single song
# play_audio("test1.mp3", volume=audio_volume)

# Example 2: Create and play playlist
songs = ["test1.mp3", "sleep.mp3"]
create_playlist(songs)
set_loop(loop_all=True)  # Loop entire playlist
play_playlist(volume=audio_volume)

# Example 3: Queue management
# add_to_queue("test3.mp3")
# print("Current queue:", get_queue())

# Example 4: Playback controls
# time.sleep(5)
# pause_audio()  # Pause
# time.sleep(2)
# resume_audio()  # Resume
# next_song()  # Skip to next
# stop_audio()  # Stop playback

# Example 5: Loop single song
# set_loop(loop_current=True)
# play_audio("test1.mp3", volume=audio_volume)
