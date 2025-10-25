# main.py (Final Version with Moods & Pre-generation)

import os
import base64
import openai
import uuid
from fastapi import FastAPI, HTTPException, Body, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import uvicorn

# --- INITIALIZATION ---
# Load environment variables from .env file (BOSON_API_KEY)
load_dotenv()

# Create the directory for our generated audio files if it doesn't exist
os.makedirs("generated_audio", exist_ok=True)

try:
    # Import voice configurations from your local config file
    from config import VOICES
    # Initialize the API client to point to the Boson AI server
    client = openai.Client(
        api_key=os.environ["BOSON_API_KEY"],
        base_url="https://hackathon.boson.ai/v1"
    )
except (ImportError, KeyError) as e:
    # Exit if the configuration is missing to prevent errors
    exit(f"[FATAL ERROR] Could not load config.py, voices, or API key. Please check your files. Details: {e}")

# Initialize the FastAPI application
app = FastAPI(title="AI Assistant Backend (Moods & Pre-generation)")

# Add CORS middleware to allow the frontend to communicate with this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- HELPER FUNCTIONS ---

def encode_audio_to_b64(filepath: str) -> str:
    """Reads an audio file and returns its base64 encoded string representation."""
    with open(filepath, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def generate_message_for_mood(user_name: str, mood: str, client: openai.Client) -> str or None:
    """Generates a personalized text message based on the selected mood using the Qwen model."""
    print(f"--- Step 1: Generating text for mood: '{mood}' ---")

    # A dictionary of high-quality prompts, one for each mood
    prompts = {
        "witty": {
            "system": "You are a smart and witty AI assistant. Your task is to create a personalized wake-up message. Respond with only the message text.",
            "user": f"Craft a unique wake-up message for a user named '{user_name}'. The tone should be smart, witty, and motivating with a touch of light humor."
        },
        "kind": {
            "system": "You are a kind, gentle, and warm AI assistant. Your task is to create a personalized wake-up message. Respond with only the message text.",
            "user": f"Craft a gentle and reassuring wake-up message for '{user_name}'. The tone should be soft, caring, and filled with positive affirmation."
        },
        "motivational": {
            "system": "You are a powerful and inspiring motivational coach. Your task is to create a personalized wake-up message. Respond with only the message text.",
            "user": f"Craft a high-energy, motivational wake-up message for '{user_name}'. The tone should be strong, direct, and encouraging, like a coach pushing them to seize the day."
        },
        "stern": {
            "system": "You are a firm but fair AI assistant who helps with discipline. Your task is to create a personalized wake-up message. Respond with only the message text.",
            "user": f"Craft a stern but caring wake-up message for '{user_name}'. The tone should be direct and firm, reminding them of their goals without being mean."
        }
    }

    selected_prompt = prompts.get(mood, prompts["witty"]) # Default to witty if mood is invalid

    try:
        response = client.chat.completions.create(
            model="Qwen3-32B-non-thinking-Hackathon",
            messages=[
                {"role": "system", "content": selected_prompt["system"]},
                {"role": "user", "content": selected_prompt["user"]}
            ],
            modalities=["text"],
            max_completion_tokens=150,
            temperature=0.9
        )
        message = response.choices[0].message.content.strip()
        if not message:
            raise ValueError("API returned an empty message.")
        print(" -> SUCCESS: Message generated.")
        return message
    except Exception as e:
        print(f" -> ERROR: Text generation failed: {e}")
        return None

def generate_and_save_audio(messages: list, output_filename: str):
    """Makes the API call to Higgs to generate audio and saves it to a file."""
    print(f"Generating audio for: {output_filename}")
    try:
        response = client.chat.completions.create(
            model="higgs-audio-generation-Hackathon",
            messages=messages,
            modalities=["audio"],
            audio={"format": "mp3"},
            stream=False
        )
        audio_bytes = base64.b64decode(response.choices[0].message.audio.data)
        with open(os.path.join("generated_audio", output_filename), "wb") as f:
            f.write(audio_bytes)
        print(f"Successfully saved {output_filename}")
    except Exception as e:
        print(f"[ERROR] Failed to generate audio for {output_filename}: {e}")

# --- API ENDPOINTS ---

@app.get("/voices")
async def get_available_voices():
    """Provides the list of available voice names to the frontend."""
    return {"voices": list(VOICES.keys())}

@app.post("/setup-alarm")
async def setup_alarm_sequence(
    background_tasks: BackgroundTasks,
    voice_name: str = Body(..., embed=True),
    user_name: str = Body(..., embed=True),
    mood: str = Body(..., embed=True)
):
    """
    Sets up the alarm by synchronously generating the first audio clip
    and then generating the rest in the background to prevent race conditions.
    """
    if voice_name not in VOICES:
        raise HTTPException(status_code=404, detail="Voice not found.")
    
    sequence_id = f"{voice_name}_{user_name.lower().replace(' ','')}_{uuid.uuid4().hex[:6]}"
    
    # --- HYBRID GENERATION: Stage 1 happens now, before responding ---
    print(f"Starting synchronous generation for Stage 1 (mood: {mood})...")
    stage1_text = generate_message_for_mood(user_name, mood, client)
    if not stage1_text:
        raise HTTPException(status_code=500, detail="Failed to generate message text.")
    
    voice_config = VOICES[voice_name]
    emotion_map = {
        "witty": "(witty, cheerful)",
        "kind": "(gentle, warm)",
        "motivational": "(energetic, clear)",
        "stern": "(firm, serious)"
    }
    emotion = emotion_map.get(mood, "(neutral)")

    base_messages = [
        {"role": "system", "content": "You are a helpful text-to-speech assistant."},
        {"role": "user", "content": voice_config["transcript"]},
        {"role": "assistant", "content": [{"type": "input_audio", "input_audio": {"data": encode_audio_to_b64(voice_config["file"]), "format": "wav"}}]},
    ]
    
    stage1_messages = base_messages + [{"role": "user", "content": f"[SPEAKER1] {emotion} {stage1_text}"}]
    generate_and_save_audio(stage1_messages, f"{sequence_id}_stage1.mp3")

    # --- BACKGROUND GENERATION: Stages 2, 3, and 4 happen after responding ---
    def background_task():
        print(f"Starting background generation for stages 2-4...")
        snooze_texts = {
            2: f"[SPEAKER1] {emotion} Hey, {user_name}, just a gentle reminder. It's time to get up.",
            3: f"[SPEAKER1] {emotion} Alright, {user_name}, this is the final nudge. Let's make it a great day!",
            4: "[SPEAKER1] (soft, curious) Good morning. I'm glad you're awake. Did you have any interesting dreams?"
        }
        for stage, text in snooze_texts.items():
            messages = base_messages + [{"role": "user", "content": text}]
            generate_and_save_audio(messages, f"{sequence_id}_stage{stage}.mp3")
        print(f"Finished background generation for {sequence_id}")

    background_tasks.add_task(background_task)
    
    # Immediately respond to the frontend, now that Stage 1 is safely generated.
    return {"message": "Alarm setup complete.", "sequence_id": sequence_id}

@app.get("/get-audio/{sequence_id}/{stage}")
async def get_alarm_audio(sequence_id: str, stage: int):
    """A simple endpoint to serve the pre-generated static audio files."""
    filepath = os.path.join("generated_audio", f"{sequence_id}_stage{stage}.mp3")
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Audio file not found or not yet generated.")
    return FileResponse(filepath, media_type="audio/mpeg")

# --- SERVER EXECUTION ---
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)