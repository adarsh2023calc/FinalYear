from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
import speech_recognition as sr
from deep_translator import GoogleTranslator
from gtts import gTTS
from pydub import AudioSegment
import tempfile
import os
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware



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
async def translate_voice(file: UploadFile = File(...)):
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
        text = recognizer.recognize_google(audio_data, language="en-IN")
    except:
        return {"error": "Speech not recognized"}

    # Translation
    translated = GoogleTranslator(
        source="auto",
        target="te"
    ).translate(text)

    # TTS
    tts = gTTS(text=translated, lang="te")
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




@app.post("/translate-youtube/")
async def translate_youtube(youtube_url: str):
    uid = str(uuid.uuid4())

    video_path = f"{uid}.mp4"
    audio_path = f"{uid}.wav"
    tts_audio_path = f"{uid}_te.mp3"
    output_video = f"{uid}_translated.mp4"

    # 1️⃣ Download YouTube video
    ydl_opts = {
        'format': 'mp4',
        'outtmpl': video_path
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([youtube_url])

    # 2️⃣ Extract audio
    video = VideoFileClip(video_path)
    video.audio.write_audiofile(audio_path)

    # 3️⃣ Speech Recognition
    with sr.AudioFile(audio_path) as source:
        audio_data = recognizer.record(source)

    try:
        text = recognizer.recognize_google(audio_data, language="en-IN")
    except:
        return {"error": "Speech recognition failed"}

    # 4️⃣ Translation
    translated_text = GoogleTranslator(
        source="auto",
        target="te"
    ).translate(text)

    # 5️⃣ Telugu TTS
    tts = gTTS(text=translated_text, lang="te")
    tts.save(tts_audio_path)

    # 6️⃣ Merge new audio with original video
    new_audio = AudioFileClip(tts_audio_path)
    final_video = video.set_audio(new_audio)
    final_video.write_videofile(output_video, codec="libx264", audio_codec="aac")

    # Cleanup
    os.remove(video_path)
    os.remove(audio_path)
    os.remove(tts_audio_path)

    return FileResponse(
        output_video,
        media_type="video/mp4",
        filename="translated_video.mp4"
    )