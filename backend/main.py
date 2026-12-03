from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Optional
import uvicorn
import sys
import os
import re
import subprocess
from dotenv import load_dotenv
load_dotenv()
from utils import perform_ocr, analyze_image_for_drugs, get_drug_rxcui, get_drug_structure_svg
from explanation import generate_clinical_explanation, generate_llm_explanation
from pydantic import BaseModel, EmailStr, field_validator
import auth

GNN_DIR = os.path.join(os.path.dirname(__file__), "gnn")
sys.path.insert(0, GNN_DIR)

app = FastAPI(title="Drug-Drug Interaction Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer(auto_error=False)


def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = auth.decode_token(credentials.credentials)
    user = auth.find_user_by_email(payload.get("sub", ""))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return auth.public_user(user)

_inference = None


def get_inference():
    global _inference
    if _inference is None:
        try:
            from inference import DDIInference
            _inference = DDIInference()
            print("GNN model loaded successfully")
        except Exception as e:
            print(f"GNN model not available: {e}")
            _inference = False
    return _inference


@app.get("/")
def read_root():
    return {"message": "DDI Detection API is running"}


@app.post("/identify-drugs")
async def identify_drugs(
    text_input: Optional[str] = Form(None),
    images: List[UploadFile] = File(None)
):
    raw_names = []
    if text_input:
        raw_names = [d.strip() for d in re.split(r'[,\n\r;]+', text_input) if d.strip()]

    if images:
        for img in images:
            contents = await img.read()
            # Use combined OCR + Gemini Vision so pill photos (no text) also get identified
            found = analyze_image_for_drugs(contents)
            raw_names.extend(found)

    seen = set()
    unique_raw_names = []
    for name in raw_names:
        name_lower = name.lower()
        if name_lower not in seen:
            seen.add(name_lower)
            unique_raw_names.append(name)

    standardized_drugs = []
    for name in unique_raw_names:
        drug_data = get_drug_rxcui(name)
        rxcui = drug_data.get("rxcui")
        smiles = drug_data.get("smiles", "C")
        svg = get_drug_structure_svg(smiles)
        standardized_drugs.append({
            "name": name,
            "rxcui": rxcui,
            "smiles": smiles,
            "svg": svg,
            "standardized": rxcui is not None,
        })

    if not standardized_drugs:
        return {
            "identified_drugs": [],
            "message": "No medications could be identified from the input. "
                       "If you uploaded a photo, make sure the tablet or label is clear and legible, "
                       "or type the drug names manually."
        }

    return {"identified_drugs": standardized_drugs}


class InteractionRequest(BaseModel):
    drugs: List[str]
    patient_age: int
    health_conditions: str
    diseases: str


@app.post("/check-interaction")
async def check_interaction(request: InteractionRequest):
    drugs = request.drugs
    patient_age = request.patient_age
    health_conditions = request.health_conditions
    diseases = request.diseases

    inf = get_inference()
    interactions = []
    confidence = 0.0

    if inf:
        try:
            interactions = inf.predict_interactions(drugs, threshold=0.5)
            if interactions:
                confidence = max(inter["probability"] for inter in interactions)
        except Exception as e:
            print(f"GNN inference error: {e}")
            interactions = []
    else:
        if len(drugs) >= 2:
            interactions.append({
                "drug_a": drugs[0],
                "drug_b": drugs[1],
                "severity": "Moderate",
                "type": "Pharmacological interaction",
                "probability": 0.6,
            })
            confidence = 0.6

    nodes = [{"id": d, "name": d, "val": 15} for d in drugs]
    links = []
    SEV_MAP = {"Major": "High", "Moderate": "Moderate", "Minor": "Low"}
    for inter in interactions:
        sev = SEV_MAP.get(inter.get("severity"), inter.get("severity", "Low"))
        inter["severity"] = sev
        color = "#ef4444" if sev == "High" else ("#f59e0b" if sev == "Moderate" else "#22c55e")
        width = 4 if sev == "High" else 2
        links.append({
            "source": inter["drug_a"],
            "target": inter["drug_b"],
            "color": color,
            "width": width,
            "type": inter.get("type", "interaction"),
            "severity": sev,
        })

    graph_data = {"nodes": nodes, "links": links}

    patient_data = {
        "age": patient_age,
        "conditions": health_conditions,
        "diseases": diseases
    }

    explanation = generate_llm_explanation(drugs, interactions, patient_data)

    severity_levels = [i.get("severity", "Low") for i in interactions]
    if "High" in severity_levels:
        overall = "High"
    elif "Moderate" in severity_levels:
        overall = "Moderate"
    elif severity_levels:
        overall = "Low"
    else:
        overall = "None"

    return {
        "interaction_found": len(interactions) > 0,
        "severity": overall,
        "confidence": round(confidence, 4),
        "explanation": explanation,
        "interactions": interactions,
        "graph_data": graph_data
    }


# ============================================================
# AUTH ENDPOINTS
# ============================================================

class SecurityQuestionItem(BaseModel):
    question: str
    answer: str


class RegisterRequest(BaseModel):
    name: str
    username: str
    dob: str
    mobile: str
    address: str
    email: EmailStr
    password: str
    confirm_password: str
    security_questions: List[SecurityQuestionItem]

    @field_validator("mobile")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        if not (v.isdigit() and len(v) == 10):
            raise ValueError("Mobile number must be exactly 10 digits")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str


class VerifyQuestionsRequest(BaseModel):
    email: str
    answers: List[str]


class ResetPasswordRequest(BaseModel):
    email: str
    answers: List[str]
    new_password: str


@app.post("/auth/register")
def register(req: RegisterRequest):
    if req.password != req.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    if len(req.security_questions) != 3:
        raise HTTPException(status_code=400, detail="Please provide exactly 3 security questions")

    user = auth.create_user(req.model_dump())
    token = auth.create_access_token({"sub": user["email"]})
    return {"message": "Registration successful", "token": token, "user": auth.public_user(user)}


@app.post("/auth/login")
def login(req: LoginRequest):
    user = auth.authenticate_user(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = auth.create_access_token({"sub": user["email"]})
    return {"message": "Login successful", "token": token, "user": auth.public_user(user)}


@app.get("/auth/me")
def get_me(current_user=Depends(get_current_user)):
    return {"user": current_user}


@app.get("/auth/security-questions")
def get_security_questions():
    return {"questions": auth.SECURITY_QUESTIONS}


class UserQuestionsRequest(BaseModel):
    email: str


@app.post("/auth/user-questions")
def get_user_questions(req: UserQuestionsRequest):
    user = auth.find_user_by_email(req.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    questions = [q.get("question") for q in user.get("security_questions", [])]
    return {"questions": questions}


@app.post("/auth/verify-questions")
def verify_questions(req: VerifyQuestionsRequest):
    user = auth.find_user_by_email(req.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not auth.verify_security_answers(req.email, req.answers):
        raise HTTPException(status_code=400, detail="Incorrect answers")
    return {"message": "Security answers verified"}


@app.post("/auth/reset-password")
def reset_password(req: ResetPasswordRequest):
    user = auth.find_user_by_email(req.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not auth.verify_security_answers(req.email, req.answers):
        raise HTTPException(status_code=400, detail="Incorrect security answers")
    if len(req.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    auth.reset_password(req.email, req.new_password)
    return {"message": "Password reset successful"}


def free_port(port: int) -> None:
    """Kill any process currently listening on the given port (Windows)."""
    if os.name != "nt":
        return
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True, text=True, check=False,
        )
        pids = set()
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                if parts:
                    pid = parts[-1]
                    if pid.isdigit():
                        pids.add(pid)
        for pid in pids:
            print(f"Port {port} in use by PID {pid}. Terminating it...")
            subprocess.run(["taskkill", "/F", "/PID", pid],
                           capture_output=True, check=False)
    except Exception:
        pass


if __name__ == "__main__":
    free_port(8000)
    uvicorn.run(app, host="0.0.0.0", port=8000)
