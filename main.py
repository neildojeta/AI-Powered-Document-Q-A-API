# backend.py
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from datetime import datetime, timedelta
from pydantic import BaseModel
from typing import Optional
import os
from langchain_community.llms import Ollama

# ---------- CONFIG ----------
SECRET_KEY = "supersecretkey"  # replace with os.getenv("JWT_SECRET") in production
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

app = FastAPI()

# CORS (so frontend JS can call backend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # in production, set to your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# OAuth2 scheme for extracting Bearer token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# ---------- JWT UTILS ----------
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# Fake DB (replace with real DB + hashed passwords)
fake_users_db = {
    "neil": {
        "username": "neil",
        "password": "1234"  # ⚠️ just demo, DO NOT store plaintext passwords
    }
}

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token: missing subject")
        return username
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

# ---------- DOC STORAGE ----------
documents = []  # keep in memory

# ---------- AUTH ROUTE ----------
@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = fake_users_db.get(form_data.username)
    if not user or form_data.password != user["password"]:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token(
        data={"sub": user["username"]},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

# ---------- PROTECTED ROUTES ----------
@app.post("/upload/")
async def upload_file(file: UploadFile = File(...), username: str = Depends(verify_token)):
    try:
        # Save to disk
        file_path = f"uploads/{file.filename}"
        os.makedirs("uploads", exist_ok=True)
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        # Also keep in memory
        try:
            text = content.decode("utf-8")
            documents.append(text)
        except Exception:
            raise HTTPException(status_code=400, detail="File must be a valid UTF-8 text file")

        return {
            "message": f"File {file.filename} uploaded successfully",
            "uploaded_by": username
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class QueryRequest(BaseModel):
    query: str

@app.post("/ask/")
async def ask_question(query: QueryRequest, username: str = Depends(verify_token)):
    try:
        if not documents:
            raise HTTPException(status_code=400, detail="No document uploaded yet.")

        # Combine all uploaded docs into one string
        doc_text = "\n".join(documents)

        # Initialize Ollama with llama3.1
        try:
            llm = Ollama(model="llama3.1:8b")  # or llama3.1:70b if pulled
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Ollama init error: {str(e)}")

        # Query LLM
        prompt = f"Answer based on the following document:\n\n{doc_text}\n\nQuestion: {query.query}"

        try:
            response = llm.invoke(prompt)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Model inference error: {str(e)}")

        return {
            "answer": response,
            "answered_for": username
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
