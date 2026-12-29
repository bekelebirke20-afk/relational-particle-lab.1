import os
import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Relational Particle Lab")
BASE = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=BASE), name="static")

class ChatRequest(BaseModel):
    message: str
    snapshot: dict = {}

@app.get("/")
def home():
    return FileResponse(os.path.join(BASE, "index.html"))

@app.post("/api/chat")
async def chat(req: ChatRequest):
    endpoint = os.getenv("MODEL_BASE_URL", "").rstrip("/")
    model = os.getenv("MODEL_NAME", "")
    api_key = os.getenv("MODEL_API_KEY", "")
    if not endpoint or not model:
        sizes = req.snapshot.get("cluster_sizes", [])
        return {"reply": (
            f"I can inspect this toy-model snapshot. It contains "
            f"{req.snapshot.get('particle_count', 0)} particles, "
            f"{req.snapshot.get('bond_count', 0)} bonds, and "
            f"{len(sizes)} connected components. Cluster sizes: {sizes}. "
            "An interesting next experiment is to change one parameter at a time "
            "and compare the exported snapshots. No external AI model is configured yet."
        )}
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a careful research assistant for a classical toy graph model. Distinguish model observations from established physics. Do not claim this is real quantum particle physics."},
            {"role": "user", "content": f"Experiment snapshot: {req.snapshot}\nQuestion: {req.message}"}
        ],
        "temperature": 0.4
    }
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(endpoint + "/chat/completions", json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
    return {"reply": data["choices"][0]["message"]["content"]}
