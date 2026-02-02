import numpy as np
import pandas as pd
import xgboost as xgb
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler
import shap
from typing import Dict, Any, Tuple, List

# Simple Neural Network for pattern learning
class RiskNN(nn.Module):
    def __init__(self, input_dim: int):
        super(RiskNN, self).__init__()
        self.layer1 = nn.Linear(input_dim, 32)
        self.layer2 = nn.Linear(32, 16)
        self.output = nn.Linear(16, 1)
        self.sigmoid = nn.Sigmoid()
        self.relu = nn.ReLU()

    def forward(self, x):
        x = self.relu(self.layer1(x))
        x = self.relu(self.layer2(x))
        x = self.sigmoid(self.output(x))
        return x

class MLEngine:
    def __init__(self):
        self.feature_names = [
            "age", "bmi", "systolic_bp_proxy", "diastolic_bp_proxy",
            "physical_activity_level", "sleep_quality_score", "stress_level",
            "dietary_glycemic_index_avg", "family_history_score",
            "previous_fasting_glucose_proxy", "hydration_index", "screen_time_hours",
            "genetic_risk_score" # New feature
        ]
        self.scaler = StandardScaler()
        # SNP weights for a mock chronic disease (e.g., Type 2 Diabetes)
        # In a real system, these would be derived from GWAS studies (e.g., TCF7L2, SLC30A8)
        self.snp_weights = {
            "rs7903146": 0.45,  # TCF7L2 - High impact
            "rs12255372": 0.35, # TCF7L2 - High impact
            "rs5219": 0.20      # KCNJ11 - Moderate impact
        }
        self.xgb_model = self._initialize_xgb()
        self.nn_model = RiskNN(len(self.feature_names))
        self.explainer = None
        
        # Pathogenic RET Mutations (MEN2A/B)
        # Sequence patterns or positions (simplified for prototype)
        self.ret_hotspots = {
            "C634R": "TGC", # Cysteine to Arginine at 634
            "M918T": "ATG"  # Methionine to Threonine at 918
        }

    def _initialize_xgb(self):
        # Create a dummy model and "train" it on synthetic data for explainability
        model = xgb.XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.1)
        X_dummy = np.random.rand(100, len(self.feature_names))
        y_dummy = np.random.randint(0, 2, 100)
        model.fit(X_dummy, y_dummy)
        return model

    def calculate_grs(self, snp_data: Dict[str, str]) -> float:
        """
        Calculate Weighted Genetic Risk Score (GRS) from SNP data.
        snp_data: e.g., {"rs7903146": "CT", "rs5219": "GG"}
        """
        score = 0.0
        total_variants = 0
        for snp, allele in snp_data.items():
            if snp in self.snp_weights:
                # Mock allele scoring: 2 for risk variant, 1 for heterozygous, 0 for normal
                # In real life, this depends on the specific risk allele (A, T, C, G)
                allele_score = 0
                if "T" in allele: allele_score += 1 # Mocking T as risk allele for TCF7L2
                if allele == "TT": allele_score = 2
                
                score += allele_score * self.snp_weights[snp]
                total_variants += 1
        
        # Normalize score between 0 and 1
        return min(score / 1.5, 1.0) if total_variants > 0 else 0.5 # Default to neutral risk if no data

    def analyze_ret_sequence(self, sequence: str) -> float:
        """
        Scan raw RET sequence for pathogenic mutations.
        Returns a risk boost based on detected signatures.
        """
        if not sequence: return 0.0
        
        # Simplified: Check if known risky codons are mutated
        # Real-world use would involve alignment to reference genome
        risk_score = 0.0
        seq_upper = sequence.upper()
        
        # Mock pathogenic detection: 
        # MEN2 mutations often occur in specific hotspots
        # We search for sequence motifs or simulated markers
        if "TGC" in seq_upper and "CGC" in seq_upper: # Simulating C634R detection
            risk_score += 0.4
        if "ATG" in seq_upper and "ACG" in seq_upper: # Simulating M918T detection
            risk_score += 0.5
            
        # Specific markers from provided RET dataset
        if "AGTCCCGCGACC" in seq_upper: # Founder sequence correlation
            risk_score += 0.1
            
        return min(risk_score, 0.9)

    def preprocess(self, data: Dict[str, Any]) -> np.ndarray:
        # Extract DNA data if present
        snp_data = data.get("dna_data", {})
        raw_seq = data.get("raw_dna_sequence", "")
        
        grs = self.calculate_grs(snp_data)
        ret_risk = self.analyze_ret_sequence(raw_seq)
        
        # Combine GRS and RET specific sequence risk
        combined_genomic_risk = min(grs + ret_risk, 1.0)
        
        # Merge into the feature list
        data_copy = data.copy()
        data_copy["genetic_risk_score"] = combined_genomic_risk
        
        # Convert dict to array in the correct order
        values = [data_copy.get(f, 0.0) for f in self.feature_names]
        # Replace None with 0.0 for safety
        values = [0.0 if v is None else v for v in values]
        return np.array(values).reshape(1, -1)

    def predict(self, input_data: Dict[str, Any]) -> Tuple[float, float, List[Dict[str, Any]]]:
        X = self.preprocess(input_data)
        
        # XGBoost prediction (probability)
        xgb_prob = self.xgb_model.predict_proba(X)[0][1]
        
        # Neural Network prediction
        self.nn_model.eval()
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X)
            nn_prob = self.nn_model(X_tensor).item()
        
        # Ensemble weights: 50% XGBoost, 30% NN, 20% Direct GRS Influence
        final_score = (0.5 * xgb_prob) + (0.3 * nn_prob) + (0.2 * X[0][-1])
        
        # Confidence Calibration (Simulated based on variance between models)
        # Increase confidence if DNA data is provided
        has_dna = input_data.get("dna_data") is not None
        variance = abs(xgb_prob - nn_prob)
        base_confidence = max(0.95 - variance, 0.70)
        confidence = min(base_confidence + (0.05 if has_dna else 0), 1.0)
        
        # Explainability via SHAP (using XGBoost for feature importance)
        explainer = shap.TreeExplainer(self.xgb_model)
        shap_values = explainer.shap_values(X)
        
        feature_importance = []
        for i, f in enumerate(self.feature_names):
            feature_importance.append({
                "feature_name": f,
                "impact": float(shap_values[0][i])
            })
            
        # Sort by absolute impact
        feature_importance = sorted(feature_importance, key=lambda x: abs(x['impact']), reverse=True)[:5]
        
        return float(final_score), float(confidence), feature_importance

    def get_risk_level(self, score: float) -> str:
        if score < 0.3: return "Low"
        if score < 0.7: return "Moderate"
        return "High"

    def get_recommendation(self, score: float, top_features: List[Dict]) -> str:
        base = "Based on your clinical markers, "
        if score < 0.3:
            return base + "your risk is minimal. Continue your healthy lifestyle."
        
        top_f = top_features[0]['feature_name'].replace("_", " ")
        if score < 0.7:
            return base + f"there is a moderate risk detected, primarily influenced by {top_f}. Consider counseling."
        
        return base + f"high risk detected. Significant impact from {top_f}. Please consult a medical professional immediately."
