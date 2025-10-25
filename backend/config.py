# config.py

# A dictionary to hold all our voice clone definitions.
# The key (e.g., "mom") is the simple name we'll use in the API.
# 'file' is the path to the audio sample.
# 'transcript' is the EXACT transcript of that audio file.

VOICES = {
    "belinda": {
        "file": "./reference_audio/belinda.wav",
        "transcript": (
            "[SPEAKER1] "
            "Twas the night before my birthday. Hooray! It's almost here! It may not be a holiday, but it's the best day of the year."
        )
    },
     "chadwick": {
        "file": "./reference_audio/chadwick.wav",
        "transcript": (
            "[SPEAKER1] "
            "Oh dear, who left all this junk lying around? Whoops, there it goes! Mind your pointed little pink head, starfish man."
        )
    },
    # You can add more voices here later
    # "dad": {
    #     "file": "./reference_audio/dad.wav",
    #     "transcript": "[SPEAKER1] This is what my dad said in his audio file."
    # }
}

