from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {"message": "API Monitor is running!"}
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {"message": "API Monitor is running!"}
