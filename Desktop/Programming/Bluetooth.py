from lib_func.Bluetooth_lib import play_audio, stop_audio, pause_audio, resume_audio, set_volume

# Set volume (xx%)[0.1min - 1.0max]
audio_volume = 0.1
set_volume(audio_volume)

# Play a song until it finishes

play_audio("test1.mp3", volume=audio_volume)
play_audio("test2.mp3", volume=audio_volume)


# Other relevant function
# stop_audio()
# pause_audio()
# resume_audio()
