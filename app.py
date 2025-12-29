from flask import Flask, render_template, request, send_from_directory
import os
from gtts import gTTS
from generate_pdf import generate_pdf
import assemblyai as aai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['STATIC_FOLDER'] = 'static'

# Initialize AssemblyAI with API key from .env
aai.settings.api_key = os.getenv("ac4679f4f1e84076ab4779debd32072a") or "ac4679f4f1e84076ab4779debd32072a"

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['STATIC_FOLDER'], exist_ok=True)

# Supported languages mapping for AssemblyAI
SUPPORTED_LANGUAGES = {
    'en': 'English', 'hi': 'Hindi', 'ta': 'Tamil', 'te': 'Telugu',
    'bn': 'Bengali', 'mr': 'Marathi', 'gu': 'Gujarati', 'kn': 'Kannada',
    'ml': 'Malayalam', 'pa': 'Punjabi'
}

# Languages that support summarization
SUMMARIZATION_SUPPORTED_LANGUAGES = ['en']

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_video():
    if 'video' not in request.files:
        return "No file uploaded", 400

    file = request.files['video']
    if file.filename == '':
        return "No file selected", 400

    language = request.form.get('language', 'en')

    # Validate language code
    if language not in SUPPORTED_LANGUAGES:
        return f"Unsupported language: {language}. Please select a supported language.", 400

    # Save video locally
    filename = file.filename
    video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(video_path)

    try:
        # Configure AssemblyAI transcription
        transcriber = aai.Transcriber()
        config = aai.TranscriptionConfig(
            language_code=language,
            speech_model=aai.SpeechModel.nano,
            summarization=language in SUMMARIZATION_SUPPORTED_LANGUAGES,
            summary_model=aai.SummarizationModel.informative if language in SUMMARIZATION_SUPPORTED_LANGUAGES else None,
            summary_type=aai.SummarizationType.paragraph if language in SUMMARIZATION_SUPPORTED_LANGUAGES else None
        )
        transcript = transcriber.transcribe(video_path, config=config)

        if transcript.error:
            return f"Transcription failed: {transcript.error}", 500

        # Use summary if available, otherwise fall back to transcript text
        summary = transcript.summary if hasattr(transcript, 'summary') and transcript.summary else transcript.text
        if not summary:
            summary = "No transcription available."

        # Add note if summarization was not available
        summary_prefix = "Video Summary:\n\n" if language in SUMMARIZATION_SUPPORTED_LANGUAGES else \
                         f"Transcription (Summary not available for {SUPPORTED_LANGUAGES[language]}):\n\n"
        summary = summary_prefix + summary

        # Generate audio
        audio_path = os.path.join(app.config['STATIC_FOLDER'], 'summary.mp3')
        try:
            tts = gTTS(text=summary, lang=language)
            tts.save(audio_path)
        except Exception:
            tts = gTTS(text=summary, lang='en')
            tts.save(audio_path)

        # Generate PDF with full summary
        pdf_path = os.path.join(app.config['STATIC_FOLDER'], 'summary.pdf')
        generate_pdf(summary, pdf_path)

        return render_template('result.html', summary=summary, video_path=filename)

    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/downloads/<filename>')
def download_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True)
