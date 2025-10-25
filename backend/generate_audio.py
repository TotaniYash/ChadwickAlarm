# generate_final_audio.py

import os
import base64
import openai
from dotenv import load_dotenv

# --- PART 1: TEXT GENERATION ---

def generate_wakeup_message(user_name: str, client: openai.Client) -> str or None:
    """
    Generates a single, personalized, witty wake-up message using the non-thinking Qwen model.
    """
    print(f"--- Step 1: Generating witty message for '{user_name}'... ---")
    
    system_prompt = "You are a witty AI assistant. Your task is to create a personalized wake-up message. Respond with only the message text. It should be short, smart, and motivating."
    user_prompt = f"Craft a unique wake-up message for a user named '{user_name}'. The tone should be witty and encouraging."
        
    try:
        response = client.chat.completions.create(
            # Using the non-thinking model for a clean, direct response
            model="Qwen3-32B-non-thinking-Hackathon", 
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            modalities=["text"],
            max_completion_tokens=150,
            temperature=0.9,
        )
        # The output from this model should be clean, so we just strip whitespace.
        message = response.choices[0].message.content.strip()

        if not message:
             raise ValueError("API returned an empty message.")

        print(" -> SUCCESS: Message generated.")
        return message

    except Exception as e:
        print(f" -> ERROR: The API call for text generation failed: {e}")
        return None

# --- PART 2: AUDIO GENERATION ---

def generate_audio_from_text(text: str, voice_config: dict, output_filename: str, client: openai.Client):
    """
    Generates an audio file from the provided text using the Higgs model and voice cloning.
    """
    print(f"\n--- Step 2: Generating audio for file '{output_filename}'... ---")
    
    # Prepend the TTS instructions (speaker tag and emotional prompt) to the message.
    text_for_tts = f" {text}"
    
    reference_audio_path = voice_config["file"]
    reference_transcript = voice_config["transcript"]

    if not os.path.exists(reference_audio_path):
        print(f" -> ERROR: The reference audio file does not exist: {reference_audio_path}")
        return

    # Helper function for base64 encoding
    def encode_audio_to_b64(filepath: str) -> str:
        with open(filepath, "rb") as audio_file:
            return base64.b64encode(audio_file.read()).decode("utf-8")

    # The required multi-part message for voice cloning with Higgs
    system_prompt = "You are an AI assistant who converts text to speech."
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": reference_transcript},
        {
            "role": "assistant",
            "content": [{"type": "input_audio", "input_audio": {"data": encode_audio_to_b64(reference_audio_path), "format": "wav"}}],
        },
        {"role": "user", "content": text_for_tts},
    ]

    try:
        response = client.chat.completions.create(
            model="higgs-audio-generation-Hackathon",
            messages=messages,
            modalities=["audio"],
            audio={"format": "mp3"},
            stream=False,
        )
        audio_b64 = response.choices[0].message.audio.data
        audio_bytes = base64.b64decode(audio_b64)
        with open(output_filename, "wb") as f:
            f.write(audio_bytes)
        print(f" -> SUCCESS! Audio saved to '{output_filename}'")
    except Exception as e:
        print(f" -> ERROR: The API call for audio generation failed: {e}")

# --- MAIN EXECUTION BLOCK ---
if __name__ == "__main__":
    # >> EDIT THESE VALUES TO CONFIGURE THE SCRIPT <<
    USER_NAME = "Yash"
    VOICE_TO_USE = "chadwick"
    OUTPUT_FILENAME = "final_wakeup_audio.mp3"
    # ------------------------------------------------
    
    print("--- Starting One-Shot Audio Generation Script ---")
    
    # Load configuration from .env and config.py
    load_dotenv()
    try:
        api_key = os.environ["BOSON_API_KEY"]
        client = openai.Client(api_key=api_key, base_url="https://hackathon.boson.ai/v1")
        from config import VOICES
    except (ImportError, KeyError) as e:
        print(f"[FATAL ERROR] Could not load config or API key. Please check your config.py and .env files. Details: {e}")
        exit()

    # --- Run the two-step process ---
    witty_message = generate_wakeup_message(USER_NAME, client)

    if witty_message:
        print(f" -> Received message: '{witty_message}'")
        
        if VOICE_TO_USE not in VOICES:
            print(f"[FATAL ERROR] Voice '{VOICE_TO_USE}' not found in config.py.")
            exit()
            
        voice_config = VOICES[VOICE_TO_USE]
        generate_audio_from_text(witty_message, voice_config, OUTPUT_FILENAME, client)
    else:
        print("\n[INFO] Script finished early because no message was generated.")

    print("\n--- Script complete ---")