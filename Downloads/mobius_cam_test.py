import cv2
import base64
import json
import os
import re
from io import BytesIO
from PIL import Image
from openai import OpenAI

client = OpenAI()

SYSTEM_PROMPT = """
You are an AI vision assistant for a smart recycling bin in a beverage store.
You look at one camera frame where exactly one item is placed near the center.
That item might be a beverage cup, a cup with lid, a straw, or some other trash.

Your goal is to decide:
- Is it a beverage cup?
- If yes, which brand (Chagee, Starbucks, Mixue, or Unknown)?
- What is the cup’s main material (paper or plastic)?
- Is there a lid attached and what is the lid material?
- Is there a straw present and what is the straw material?

Respond with ONLY valid JSON in this schema:
{
  "is_cup": bool,
  "brand": "Chagee" | "Starbucks" | "Mixue" | "Zus" | "Texas Chicken" | "Unknown",
  "material": "paper" | "plastic" | "other",
  "has_lid": bool,
  "lid_material": "plastic" | "paper" | "none",
  "has_straw": bool,
  "straw_material": "plastic" | "paper" | "none",
  "confidence": float
}

Confidence is from 0.0 to 1.0.
If you are not highly certain about the brand, always choose "Unknown" instead of guessing.
"""

def capture_frame_from_webcam():
    cap = cv2.VideoCapture(0)  # 0 = default camera
    if not cap.isOpened():
        raise RuntimeError("Could not open webcam")

    print("Press SPACE to capture an image, or ESC to quit.")
    frame = None

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        cv2.imshow("Mobius Camera - Press SPACE to capture", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == 27:  # ESC
            frame = None
            break
        elif key == 32:  # SPACE
            # Capture this frame
            break

    cap.release()
    cv2.destroyAllWindows()
    return frame

def frame_to_base64_jpeg(frame):
    # Convert OpenCV BGR image to RGB PIL Image
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(rgb)

    # Save to buffer as JPEG
    buffer = BytesIO()
    pil_img.save(buffer, format="JPEG")
    img_bytes = buffer.getvalue()

    # Encode as base64
    b64 = base64.b64encode(img_bytes).decode("utf-8")
    return f"data:image/jpeg;base64,{b64}"

def _extract_json_from_text(text: str):
    """
    Try to robustly extract a JSON object from a model response that may
    include extra prose or markdown code fences.
    """
    text = text.strip()

    # First, try direct parse (works when it's pure JSON)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to extract from ```json ... ``` or ``` ... ``` code fences
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence_match:
        fenced = fence_match.group(1).strip()
        try:
            return json.loads(fenced)
        except json.JSONDecodeError:
            pass

    # Fallback: scan for first balanced {...} block and try to parse it
    start = text.find("{")
    while start != -1:
        brace_depth = 0
        end = None
        for i, ch in enumerate(text[start:], start):
            if ch == "{":
                brace_depth += 1
            elif ch == "}":
                brace_depth -= 1
                if brace_depth == 0:
                    end = i + 1
                    break
        if end is not None:
            candidate = text[start:end]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                # If this candidate fails, search for the next '{'
                start = text.find("{", start + 1)
                continue
        else:
            break

    # If everything fails, re-raise a JSON error so existing handling applies
    raise json.JSONDecodeError("Could not extract valid JSON from model output", text, 0)

def call_openai_vision(b64_image):
    response = client.responses.create(
        model="gpt-4.1-mini",  # or "gpt-4.1" if you want max quality
        input=[
            {
                "role": "system",
                "content": [
                    {
                        "type": "input_text",
                        "text": SYSTEM_PROMPT
                    }
                ]
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": "Analyze this image and output ONLY the JSON."
                    },
                    {
                        "type": "input_image",
                        "image_url": b64_image  # <-- STRING, NOT OBJECT
                    }
                ]
            }
        ],
        max_output_tokens=300
    )

    # Grab the output_text block(s)
    content_blocks = response.output[0].content
    full_text = ""
    for block in content_blocks:
        if getattr(block, "type", None) == "output_text":
            full_text += block.text

    full_text = full_text.strip()

    print("\nRaw model output:")
    print(full_text)

    try:
        result = _extract_json_from_text(full_text)
    except json.JSONDecodeError:
        print("\nFailed to parse JSON. Check the raw output above.")
        raise

    return result


import requests
DEFAULT_API_BASE_URL = "http://mobiusvision.com.my"
DEFAULT_BIN_ID = "1234"  # Starbucks-Bin hardware identifier
DEFAULT_USER_ID = "1"


def _resolve_env_config():
    base_url = os.getenv("MOBIUS_API_BASE_URL", DEFAULT_API_BASE_URL).rstrip("/")
    bin_id = os.getenv("MOBIUS_BIN_ID", DEFAULT_BIN_ID)
    user_id_value = os.getenv("MOBIUS_USER_ID", DEFAULT_USER_ID)
    try:
        user_id = int(user_id_value)
    except ValueError:
        user_id = user_id_value
    return base_url, bin_id, user_id


def send_to_laravel(ai_result, user_id=None, bin_id=None, timeout=2.0):
    """
    Sends the AI result JSON to the Laravel backend using environment configuration.
    Non-fatal: if the API can't be reached, we just log and continue.
    """
    base_url, env_bin_id, env_user_id = _resolve_env_config()
    resolved_bin_id = bin_id if bin_id is not None else env_bin_id
    resolved_user_id = user_id if user_id is not None else env_user_id
    url = f"{base_url}/api/cup-events"

    payload = {
        "bin_id": resolved_bin_id,
        "user_id": resolved_user_id,  # optional, can be None
        "ai_result": ai_result
    }

    try:
        response = requests.post(url, json=payload, timeout=timeout)
        response.raise_for_status()

        print("\n=== Laravel Response ===")
        print(response.json())
        return response.json()

    except requests.exceptions.Timeout:
        print(f"\n[WARN] Timeout sending to Laravel at {url}. Skipping this event.")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"\n[WARN] Could not connect to Laravel at {url}: {e}")
        return None
    except requests.exceptions.RequestException as e:
        print("\n[WARN] Failed to send data to Laravel (other error):")
        print(e)
        return None



def compute_points(ai_result):
    """
    Simple scoring logic used for demo logging.
    """
    points = 0
    if ai_result.get("is_cup"):
        points += 10
        if ai_result.get("has_lid"):
            points += 5
        if ai_result.get("has_straw"):
            points += 5
    return points


def run_loop():
    """
    Continuously captures frames while the bin is active.
    SPACE captures an item, ESC exits the loop.
    """
    print("Starting Mobius camera loop. Press ESC to exit.")
    base_url, resolved_bin_id, resolved_user_id = _resolve_env_config()
    print(
        f"Using Laravel host {base_url} with bin_id={resolved_bin_id} and user_id={resolved_user_id}."
    )

    while True:
        try:
            frame = capture_frame_from_webcam()
        except RuntimeError as exc:
            print(f"Webcam error: {exc}")
            break

        if frame is None:
            print("ESC pressed. Closing camera loop.")
            break

        try:
            print("Encoding image...")
            b64_image = frame_to_base64_jpeg(frame)

            print("Calling OpenAI Vision API...")
            ai_result = call_openai_vision(b64_image)

            print("\n=== Inference Result ===")
            print(json.dumps(ai_result, indent=2))

            laravel_response = send_to_laravel(
                ai_result,
                user_id=resolved_user_id,
                bin_id=resolved_bin_id
            )
            if laravel_response is not None:
                brand = ai_result.get("brand") or "Unknown"
                points = compute_points(ai_result)
                print(f"[OK] Sent event to Laravel – brand={brand}, points={points}")

        except Exception as exc:
            print(f"\nError during processing: {exc}")


if __name__ == "__main__":
    run_loop()
