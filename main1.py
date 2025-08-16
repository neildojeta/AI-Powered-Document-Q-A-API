from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from langchain_community.llms import Ollama
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Store documents in memory
documents = []


# Upload Endpoint
@app.post("/upload/")
async def upload_file(file: UploadFile = File(...)):
    try:
        content = await file.read()
        text = content.decode("utf-8")

        documents.append(text)
        logger.info(f"Uploaded file: {file.filename} with {len(text)} characters")

        return {"message": "File uploaded successfully", "filename": file.filename}
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Request Body for Ask Endpoint
class QueryRequest(BaseModel):
    query: str


# Ask Endpoint
@app.post("/ask/")
async def ask_question(query: QueryRequest):
    try:
        if not documents:
            raise HTTPException(status_code=400, detail="No document uploaded yet.")

        # Combine all uploaded docs into one string
        doc_text = "\n".join(documents)

        # Initialize Ollama with llama3.1
        try:
            llm = Ollama(model="llama3.1:8b")  # or llama3.1:70b if you pulled that
        except Exception as e:
            logger.error(f"Ollama model init failed: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Ollama error: {str(e)}")

        # Query LLM
        prompt = f"Answer based on the following document:\n\n{doc_text}\n\nQuestion: {query.query}"
        logger.info(f"Asking model with query: {query.query}")

        try:
            response = llm.invoke(prompt)
        except Exception as e:
            logger.error(f"Model inference failed: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Model inference error: {str(e)}")

        return {"answer": response}

    except Exception as e:
        logger.error(f"General error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
