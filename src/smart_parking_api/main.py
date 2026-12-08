from fastapi import FastAPI

app = FastAPI(
    title="Smart Parking API",
    version="0.1.0",
    description="API pentru gestionarea accesului, locurilor și tarifelor într-o parcare.",
)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
