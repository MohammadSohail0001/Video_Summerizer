from flask import Flask, render_template, request, send_from_directory
import os
from gtts import gTTS
from dotenv import load_dotenv
import assemblyai as aai
from generate_pdf import generate_pdf

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Config
UPLOAD_FOLDER = "uploads"
STATIC_FOLDER = "static"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["STATIC_FOLDER"] = STATIC_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_FOLDER, exist_ok=True)

# AssemblyAI API Key
ASSEMBLYAI_API_KEY = os.getenv("ac4679f4f1e84076ab4779debd32072a")

if not ASSEMBLYAI_API_KEY:
    raise ValueError("ac4679f4f1e84076ab4779debd32072a")

aai.settings.api_key = ASSEMBLYAI_API_KEY


# Supported languages
SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "bn": "Bengali",
    "mr": "Marathi",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "pa": "Punjabi"
}

SUMMARIZATION_SUPPORTED_LANGUAGES = ["en"]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_video():
    if "video" not in request.files:
        return "No file uploaded", 400

    file = request.files["video"]
    if file.filename == "":
        return "No file selected", 400

    language = request.form.get("language", "en")

    if language not in SUPPORTED_LANGUAGES:
        return f"Unsupported language: {language}", 400

    video_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(video_path)

    try:
        transcriber = aai.Transcriber()

        config = aai.TranscriptionConfig(
            language_code=language,
            speech_model=aai.SpeechModel.nano,
            summarization=language in SUMMARIZATION_SUPPORTED_LANGUAGES,
            summary_model=aai.SummarizationModel.informative
            if language in SUMMARIZATION_SUPPORTED_LANGUAGES else None,
            summary_type=aai.SummarizationType.paragraph
            if language in SUMMARIZATION_SUPPORTED_LANGUAGES else None
        )

        transcript = transcriber.transcribe(video_path, config=config)

        if transcript.error:
            return f"Transcription failed: {transcript.error}", 500

        summary_text = (
            transcript.summary
            if transcript.summary
            else transcript.text
        )

        if not summary_text:
            summary_text = "No transcription available."

        prefix = (
            "Video Summary:\n\n"
            if language in SUMMARIZATION_SUPPORTED_LANGUAGES
            else f"Transcription (Summary not available for {SUPPORTED_LANGUAGES[language]}):\n\n"
        )

        summary = prefix + summary_text

        # Generate audio
        audio_path = os.path.join(STATIC_FOLDER, "summary.mp3")
        try:
            gTTS(text=summary, lang=language).save(audio_path)
        except Exception:
            gTTS(text=summary, lang="en").save(audio_path)

        # Generate PDF
        pdf_path = os.path.join(STATIC_FOLDER, "summary.pdf")
        generate_pdf(summary, pdf_path)

        return render_template(
            "result.html",
            summary=summary,
            video_path=file.filename
        )

    except Exception as e:
        return f"Error: {str(e)}", 500


@app.route("/downloads/<filename>")
def download_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)

