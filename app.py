import json, os, re, requests, base64
from fastapi import FastAPI
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

app = FastAPI(title="TRENDORA AI FREE")

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
SD_URL = "http://127.0.0.1:7860/sdapi/v1/txt2img"
MODEL_NAME = "gemma:2b"

# ===== Storage =====
HISTORY_FILE = "history.json"
IMAGE_DIR = "images"
os.makedirs(IMAGE_DIR, exist_ok=True)

history = []
if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        history = json.load(f)

# ===== Models =====
class ContentRequest(BaseModel):
    topic: str
    content_type: str
    language: str

class DailyScheduleRequest(ContentRequest):
    hour: int
    minute: int

# ===== Scheduler =====
scheduler = BackgroundScheduler()
scheduler.start()

# ===== Utils =====
def clean_text(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"#+\s*", "", text)
    text = re.sub(r"`+", "", text)
    return text.strip()

def generate_content(topic, content_type, language):
    prompt = f"""
You are a social media copywriter.
Write a {content_type} about: {topic}
Language: {language}
Rules:
- Only text
- No markdown
- Make it short and marketing style.
"""
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "options": {"num_predict": 120, "temperature": 0.7}
    }

    r = requests.post(OLLAMA_URL, json=payload, timeout=300)
    data = r.json()
    return clean_text(data.get("response", ""))

def generate_image(topic):
    payload = {
        "prompt": f"professional instagram product photo of {topic}, cinematic lighting, 4k, luxury",
        "steps": 25,
        "width": 512,
        "height": 512
    }

    r = requests.post(SD_URL, json=payload, timeout=300)
    data = r.json()

    image_base64 = data["images"][0]
    image_bytes = base64.b64decode(image_base64)

    filename = f"{topic.replace(' ','_')}.png"
    path = os.path.join(IMAGE_DIR, filename)

    with open(path, "wb") as f:
        f.write(image_bytes)

    return path

# ===== Routes =====
@app.get("/")
def root():
    return {"message": "TRENDORA AI is running 🚀"}

@app.post("/generate")
def generate(req: ContentRequest):
    text_result = generate_content(req.topic, req.content_type, req.language)
    image_path = generate_image(req.topic)

    item = {
        "topic": req.topic,
        "type": req.content_type,
        "language": req.language,
        "result": text_result,
        "image": image_path
    }

    history.append(item)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

    return JSONResponse(content=item)

@app.get("/history")
def get_history():
    return history

@app.get("/ui", response_class=HTMLResponse)
def ui():
    return """
<html>
<body style="font-family:Arial;padding:40px;background:#f7f7f7">
<h2>TRENDORA AI 🚀</h2>

<input id="topic" placeholder="parfum luxe"><br><br>

<select id="type">
<option value="post">Post</option>
<option value="reel">Reel</option>
<option value="ad">Ad</option>
</select><br><br>

<select id="lang">
<option value="fr">Français</option>
<option value="en">English</option>
<option value="ar">Arabic</option>
</select><br><br>

<button onclick="generate()">Generate</button>

<h3>📝 Text</h3>
<pre id="result"></pre>

<h3>📸 Image</h3>
<img id="img" width="350"/>

<script>
async function generate(){
 let r = await fetch('/generate',{
 method:'POST',
 headers:{'Content-Type':'application/json'},
 body:JSON.stringify({
 topic:topic.value,
 content_type:type.value,
 language:lang.value
 })
 });

 let d = await r.json();
 result.innerText = d.result;
 img.src = d.image + "?t=" + Date.now();
}
</script>
</body>
</html>
"""
