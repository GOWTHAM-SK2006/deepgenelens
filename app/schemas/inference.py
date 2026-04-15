from pydantic import BaseModel, Field
from typing import List, Optional, Dict

class InferenceInput(BaseModel):
    # Patient Info
    patient_name: Optional[str] = Field("Patient", description="Patient name for report")
    
    # Physiological Proxies
    age: int = Field(..., ge=0, le=120)
    bmi: float = Field(..., ge=10, le=60)
    systolic_bp_proxy: float = Field(..., description="Simulated systolic reading")
    diastolic_bp_proxy: float = Field(..., description="Simulated diastolic reading")
    
    # Lifestyle Markers
    physical_activity_level: float = Field(..., ge=0, le=10)
    sleep_quality_score: float = Field(..., ge=0, le=10)
    stress_level: float = Field(..., ge=0, le=10)
    dietary_glycemic_index_avg: float = Field(..., ge=0, le=100)
    
    # Historical Data
    family_history_score: float = Field(..., ge=0, le=1)
    previous_fasting_glucose_proxy: Optional[float] = None
    
    # Derived Features
    hydration_index: float = Field(..., ge=0, le=1)
    screen_time_hours: float = Field(..., ge=0, le=24)
    
    # DNA / Genomic Data (Optional)
    dna_data: Optional[Dict[str, str]] = Field(None, description="SNP data: {'rsID': 'Allele'}")
    raw_dna_sequence: Optional[str] = Field(None, description="Raw DNA sequence string")

    class Config:
        schema_extra = {
            "example": {
                "patient_name": "John Doe",
                "age": 35, "bmi": 24.5,
                "systolic_bp_proxy": 120, "diastolic_bp_proxy": 80,
                "physical_activity_level": 7.5, "sleep_quality_score": 8.0,
                "stress_level": 3.0, "dietary_glycemic_index_avg": 45.0,
                "family_history_score": 0.5, "hydration_index": 0.8,
                "screen_time_hours": 4.5,
                "dna_data": {"rs7903146": "CT", "rs5219": "GG"}
            }
        }

class FeatureImportance(BaseModel):
    feature_name: str
    impact: float

class DiseasePrediction(BaseModel):
    disease: str
    risk_score: float
    risk_level: str
    icon: str

class MutationInfo(BaseModel):
    position: int
    length: int
    pattern: str
    disease: str
    significance: str
    type: str

class PredictionResult(BaseModel):
    risk_score: float = Field(..., description="0-1 probability of risk")
    risk_level: str
    confidence_score: float
    top_features: List[FeatureImportance]
    recommendation: str
    model_version: str = "v1.0.0-ensemble"

class DiagnosisResult(BaseModel):
    timestamp: str
    primary_diagnosis: str
    primary_risk_score: float
    primary_risk_level: str
    confidence_score: float
    diseases: List[DiseasePrediction]
    mutations: List[MutationInfo]
    dna_sequence: str = ""
    reasons: List[str]
    top_features: List[FeatureImportance]
    recommendation: str
    model_version: str = "v2.0.0-multi-disease-ensemble"
