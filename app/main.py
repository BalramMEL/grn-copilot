from fastapi import FastAPI

app = FastAPI(title="GRN Copilot")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
