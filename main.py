import os
import tempfile
import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import google.generativeai as genai
from dotenv import load_dotenv
from pydantic import BaseModel
import hashlib

# ✅ Load environment variables from .env file
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="AMD Audio Detector API")

# ✅ Allow frontend access (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for now
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Configure API key from .env
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    print("❌ GOOGLE_API_KEY not found! Make sure it's defined in your .env file.")
    raise SystemExit("Missing GOOGLE_API_KEY in .env file.")
else:
    print("✅ GOOGLE_API_KEY loaded successfully.")

# ✅ Configure Gemini
genai.configure(api_key=GOOGLE_API_KEY)

# ✅ Initialize model
model = genai.GenerativeModel("models/gemini-2.5-flash")

# ✅ In-memory “database”
USERS_DB = {}

# ✅ Pydantic models
class SignupRequest(BaseModel):
    name: str
    email: str
    password: str

class SigninRequest(BaseModel):
    email: str
    password: str


@app.get("/")
def root():
    return {"message": "AMD Detector API is running successfully 🚀"}


# ✅ SIGNUP endpoint
@app.post("/signup")
async def signup(user: SignupRequest):
    if user.email in USERS_DB:
        raise HTTPException(status_code=400, detail="User already exists")

    hashed_password = hashlib.sha256(user.password.encode()).hexdigest()
    USERS_DB[user.email] = {
        "name": user.name,
        "password": hashed_password
    }

    print(f"✅ New user registered: {user.email}")
    return {"message": "User created successfully"}


# ✅ SIGNIN endpoint
@app.post("/signin")
async def signin(user: SigninRequest):
    # Check if user exists
    if user.email not in USERS_DB:
        raise HTTPException(status_code=404, detail="User not found")

    # Verify password
    hashed_input = hashlib.sha256(user.password.encode()).hexdigest()
    if USERS_DB[user.email]["password"] != hashed_input:
        raise HTTPException(status_code=401, detail="Invalid password")

    print(f"✅ {user.email} logged in successfully")
    return {"message": "Login successful", "user": USERS_DB[user.email]["name"]}


# ✅ AUDIO analysis endpoint
@app.post("/analyze")

async def analyze_audio(file: UploadFile = File(...)):
    """
    Uploads an audio file and analyzes it using Gemini.
    """
    if not GOOGLE_API_KEY:
        raise HTTPException(status_code=500, detail="GOOGLE_API_KEY not set.")

    if file.content_type not in ["audio/wav", "audio/mpeg"]:
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload WAV or MP3.")

    try:
        # Save temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
            tmp_file.write(await file.read())
            tmp_path = tmp_file.name

        # Prepare AI analysis prompt
        prompt = (
            "You are an advanced telephony AI. "
            "Analyze the uploaded audio and determine if the voice belongs to: "
            "(1) a real human answering a phone call, or "
            "(2) a voicemail or answering machine message. "
            "Listen carefully for patterns like pre-recorded greetings, beep tones, or unnatural pauses. "
            "Return your answer strictly in JSON format as follows: "
            "{\"label\": \"human\" or \"machine\", \"confidence\": <number between 0 and 1>, \"reason\": \"short explanation\"}."
        )

        # Call Gemini API
        with open(tmp_path, "rb") as audio_file:
            response = model.generate_content([
                {"role": "user", "parts": [
                    {"mime_type": file.content_type, "data": audio_file.read()},
                    {"text": prompt}
                ]}
            ])

        os.remove(tmp_path)

        # Return clean response
        return {"result": response.text if hasattr(response, "text") else str(response)}

    except Exception as e:
        print("❌ Error:", e)
        raise HTTPException(status_code=500, detail=str(e))


# ✅ Run FastAPI app
if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
