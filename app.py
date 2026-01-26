from fastapi import FastAPI, UploadFile, File,Query
from fastapi.responses import FileResponse
import speech_recognition as sr
from deep_translator import GoogleTranslator
from gtts import gTTS
from pydub import AudioSegment
import tempfile
import os
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uuid
import yt_dlp 
from moviepy  import VideoFileClip, AudioFileClip
from fastapi import Form
from youtube_transcript_api import YouTubeTranscriptApi



def extract_video_id(url: str):
    pattern = r"(?:v=|youtu\.be/|embed/|shorts/)([A-Za-z0-9_-]{11})"
    match = re.search(pattern, url)
    return match.group(1) if match else None


app = FastAPI(title="English → Telugu Voice Translator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all (dev only)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


recognizer = sr.Recognizer()

app.mount("/static", StaticFiles(directory="static"), name="static")

recognizer = sr.Recognizer()


@app.get("/")
def serve_index():
    return FileResponse("static/index.html")

@app.post("/translate-voice/")
async def translate_voice(file: UploadFile = File(...),
    source_lang: str = Form("en"),
    target_lang: str = Form("te")
):


    # Save uploaded audio
    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as temp_audio:
        temp_audio.write(await file.read())
        webm_path = temp_audio.name

    # Convert webm → wav
    wav_path = webm_path.replace(".webm", ".wav")
    audio = AudioSegment.from_file(webm_path, format="webm")
    audio.export(wav_path, format="wav")

    # Speech Recognition
    with sr.AudioFile(wav_path) as source:
        audio_data = recognizer.record(source)

    try:
        text = recognizer.recognize_google(audio_data, language=source_lang)
    except:
        return {"error": "Speech not recognized"}

    # Translation
    translated = GoogleTranslator(
        source="auto",
        target=target_lang
    ).translate(text)

    # TTS
    tts = gTTS(text=translated, lang=target_lang)
    mp3_path = wav_path.replace(".wav", ".mp3")
    tts.save(mp3_path)

    # Cleanup input files
    os.remove(webm_path)
    os.remove(wav_path)

    return FileResponse(
        mp3_path,
        media_type="audio/mpeg",
        filename="translated.mp3"
    )







from fastapi import FastAPI
from fastapi.responses import JSONResponse

from deep_translator import GoogleTranslator
from gtts import gTTS
import uuid
import os

import re



@app.post("/translate-youtube/")
async def translate_youtube(youtube_url:str = Query(...)):
    video_id = extract_video_id(youtube_url)
    ytt_api = YouTubeTranscriptApi()
    if not video_id:
        return JSONResponse({"error": "Invalid YouTube URL"}, status_code=400)

    # 1️⃣ Fetch English transcript
    try:
        transcript = ytt_api.fetch(
        video_id=video_id,
        languages=["en-GB", "en"]
        )
        text=""

        for snippet in transcript:
            text+=snippet.text
        
        full_caption= text
        text=text[:500]

        

    except Exception as e:
        print(e)
        return JSONResponse(
            {"error": "English captions not available"},
            status_code=400
        )

    # 2️⃣ Translate to Telugu
    translated_text = GoogleTranslator(
        source="auto",
        target="te"
    ).translate(text)

    # 3️⃣ Generate Telugu audio
    output_audio = f"/tmp/{uuid.uuid4()}.mp3"
    tts = gTTS(text=translated_text, lang="te")
    tts.save(output_audio)

    # 4️⃣ Return audio file
    return FileResponse(
        output_audio,
        media_type="audio/mpeg",
        filename="translated_telugu_audio.mp3",
    
    )




@app.post("/translate-youtube-captions/")
async def translate_youtube_captions(youtube_url: str = Query(...)):
    video_id = extract_video_id(youtube_url)
    ytt_api = YouTubeTranscriptApi()

    if not video_id:
        return JSONResponse(
            {"error": "Invalid YouTube URL"},
            status_code=400
        )

    # 1️⃣ Fetch English transcript
    try:
        transcript = ytt_api.fetch(
            video_id=video_id,
            languages=["en-GB", "en"]
        )

        full_caption = ""
        for snippet in transcript:
            full_caption += snippet.text + " "

    except Exception as e:
        print(e)
        return JSONResponse(
            {"error": "English captions not available"},
            status_code=400
        )

    # 2️⃣ Translate FULL caption to Telugu
    translated_caption = GoogleTranslator(
        source="auto",
        target="te"
    ).translate(full_caption[:200])

    # 3️⃣ Return captions only
    return {
        "video_id": video_id,
        "english_caption": full_caption.strip(),
        "telugu_caption": translated_caption
    }

