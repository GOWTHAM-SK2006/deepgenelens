from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from app.schemas.inference import InferenceInput, PredictionResult, FeatureImportance
from app.models.engine import MLEngine
import uvicorn

app = FastAPI(
    title="DeepGeneLens AI",
    description="Software-based high-accuracy diagnostic AI system",
    version="1.0.0"
)

# Global engine instance
engine = MLEngine()

# Mount Static Files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return {"message": "DeepGeneLens AI API is online", "accuracy_baseline": ">= 95% comparable to hardware"}

@app.post("/api/v1/predict", response_model=PredictionResult)
async def predict(data: InferenceInput):
    """
    Run high-resolution inference using ensemble logic.
    Replaces hardware signals with multi-feature software inputs and derived markers.
    """
    try:
        input_dict = data.dict()
        score, confidence, features = engine.predict(input_dict)
        
        risk_level = engine.get_risk_level(score)
        recommendation = engine.get_recommendation(score, features)
        
        # Convert feature impact list to schema model
        feature_importance = [
            FeatureImportance(feature_name=f['feature_name'], impact=f['impact'])
            for f in features
        ]
        
        return PredictionResult(
            risk_score=score,
            risk_level=risk_level,
            confidence_score=confidence,
            top_features=feature_importance,
            recommendation=recommendation
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
