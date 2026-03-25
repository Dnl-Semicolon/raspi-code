import os, json, asyncio, base64
import numpy as np
import sounddevice as sd
import websockets

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

PROMPT_ID = "pmpt_6920ae4940c08190ac60b3f7ad398b920a6852578e259380"
PROMPT_VERSION = "3"

# Realtime model (use the one you enabled in Playground)
REALTIME_URL = "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview"

# Audio config: 16kHz mono PCM16 is the standard for realtime
SR = 16000
CHUNK_MS = 20
CHUNK = int(SR * CHUNK_MS / 1000)

async def mobius():
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "OpenAI-Beta": "realtime=v1",
    }

    async with websockets.connect(REALTIME_URL, extra_headers=headers) as ws:
        # 1) Attach your saved prompt to the session
        await ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "prompt": {
                    "id": PROMPT_ID,
                    "version": PROMPT_VERSION
                },
                "voice": "alloy",  # pick your voice
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm16",
                "turn_detection": {"type": "server_vad"}
            }
        }))

        # 2) Trigger the assistant to speak FIRST (your greeting)
        await ws.send(json.dumps({
            "type": "response.create",
            "response": {
                "modalities": ["audio"],
                "instructions": "Start a new session greeting now."
            }
        }))

        # --- mic stream up ---
        mic_stream = sd.InputStream(
            samplerate=SR, channels=1, dtype="int16", blocksize=CHUNK
        )
        mic_stream.start()

        # --- speaker stream down ---
        spk_stream = sd.OutputStream(
            samplerate=SR, channels=1, dtype="int16"
        )
        spk_stream.start()

        async def send_mic():
            while True:
                data, _ = mic_stream.read(CHUNK)  # int16
                b64 = base64.b64encode(data.tobytes()).decode("utf-8")
                await ws.send(json.dumps({
                    "type": "input_audio_buffer.append",
                    "audio": b64
                }))

        async def recv_audio():
            buffer = bytearray()
            while True:
                msg = json.loads(await ws.recv())

                # audio chunks from model
                if msg.get("type") == "response.audio.delta":
                    audio_b64 = msg["delta"]
                    buffer.extend(base64.b64decode(audio_b64))

                    # play in small frames
                    while len(buffer) >= CHUNK * 2:
                        frame = buffer[:CHUNK * 2]
                        buffer = buffer[CHUNK * 2:]
                        samples = np.frombuffer(frame, dtype=np.int16)
                        spk_stream.write(samples)

                # optional debug
                if msg.get("type") in ["error", "session.created"]:
                    print(msg)

        await asyncio.gather(send_mic(), recv_audio())

if __name__ == "__main__":
    if not OPENAI_API_KEY:
        raise SystemExit("Set OPENAI_API_KEY first.")
    asyncio.run(mobius())
