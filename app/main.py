from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.schemas.inference import InferenceInput, PredictionResult, DiagnosisResult, FeatureImportance
from app.models.engine import MLEngine
import uvicorn
import os

app = FastAPI(
    title="DeepGeneLens AI",
    description="Multi-disease diagnostic AI with DNA mutation analysis",
    version="2.0.0"
)

engine = MLEngine()

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.post("/api/v1/predict", response_model=PredictionResult)
async def predict(data: InferenceInput):
    """Legacy single-disease prediction endpoint."""
    try:
        input_dict = data.dict()
        score, confidence, features = engine.predict(input_dict)
        return PredictionResult(
            risk_score=score,
            risk_level=engine.get_risk_level(score),
            confidence_score=confidence,
            top_features=[FeatureImportance(**f) for f in features],
            recommendation=engine.get_recommendation(score, features)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/diagnose", response_model=DiagnosisResult)
async def diagnose(data: InferenceInput):
    """Full multi-disease diagnosis with mutations and explainability."""
    try:
        result = engine.diagnose(data.dict())
        return DiagnosisResult(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
