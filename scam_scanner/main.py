from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import numpy as np
import joblib
from tensorflow.keras.models import load_model

# Import TensorFlow neural network trained on email text data
# TF-IDF vectorizer transforms input text into numerical vectors for the model
model = load_model("savedmodels/final_model.h5")
vectorizer = joblib.load("savedmodels/tfidf_vectorizer.pkl")

# Initialize FastAPI
app = FastAPI()

# Enable CORS so the Chrome Extension can communicate with API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Defined expected input
class EmailData(BaseModel):
    sender: Optional[str] = None
    subject: Optional[str] = None
    body: str


# Health check
@app.get("/")
async def read_root():
    return {"message": "FastAPI is working!"}


# Takes in an email, vectorizes the content, predicts scam likelihood, and returns a detailed risk assessment.
@app.post("/predict")
async def analyze_email(email_data: EmailData):

    # Combine text safely (handle None values)
    text_data = (
        (email_data.sender or "")
        + " "
        + (email_data.subject or "")
        + " "
        + (email_data.body or "")
    ).strip()

    if not text_data:
        raise HTTPException(status_code=400, detail="No email content provided.")

    X_text = vectorizer.transform([text_data]).toarray()

    # Count URLs safely
    url_count = (email_data.body or "").count("http://") + (
        email_data.body or ""
    ).count("https://")

    X_urls = np.array([[url_count]])
    X = np.hstack([X_text, X_urls])

    prediction_prob = model.predict(X, verbose=0)[0][0]
    prediction = 1 if prediction_prob >= 0.5 else 0
    confidence = float(prediction_prob if prediction == 1 else 1 - prediction_prob)

    if prediction == 1:
        label = "scam"
        reasons = []

        if url_count > 3:
            reasons.append(f"Contains {url_count} URLs")
        if any(
            word in (email_data.body or "").lower()
            for word in ["urgent", "verify", "suspended", "click here", "act now"]
        ):
            reasons.append("Contains suspicious urgency keywords")
        if email_data.sender and not any(
            domain in email_data.sender.lower()
            for domain in [".com", ".org", ".edu", ".gov"]
        ):
            reasons.append("Suspicious sender address")

        if confidence >= 0.5:
            risk = "high"
            if not reasons:
                reasons = ["High confidence scam detection"]
        else:
            risk = "medium"
            if not reasons:
                reasons = ["Possible scam indicators detected"]
    else:
        label = "not_scam"
        risk = "low"
        reasons = ["No significant scam indicators found"]

    return {"risk": risk, "label": label, "confidence": confidence, "reasons": reasons}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
