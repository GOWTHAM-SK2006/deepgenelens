import numpy as np
import pandas as pd
import xgboost as xgb
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler
import shap
from typing import Dict, Any, Tuple, List
from datetime import datetime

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
            "genetic_risk_score"
        ]
        self.scaler = StandardScaler()
        self.snp_weights = {
            "rs7903146": 0.45, "rs12255372": 0.35, "rs5219": 0.20
        }
        self.xgb_model = self._initialize_xgb()
        self.nn_model = RiskNN(len(self.feature_names))
        self.explainer = None
        self.ret_hotspots = {"C634R": "TGC", "M918T": "ATG"}

        # Disease-specific feature weight profiles
        self.disease_profiles = {
            "Type 2 Diabetes": {
                "weights": {
                    "bmi": 0.20, "dietary_glycemic_index_avg": 0.18,
                    "family_history_score": 0.15, "genetic_risk_score": 0.20,
                    "age": 0.10, "physical_activity_level": -0.12,
                    "hydration_index": -0.05
                },
                "base_offset": 0.0, "icon": "🩸"
            },
            "Cardiovascular Disease": {
                "weights": {
                    "systolic_bp_proxy": 0.22, "diastolic_bp_proxy": 0.15,
                    "stress_level": 0.18, "bmi": 0.12,
                    "physical_activity_level": -0.15, "age": 0.13,
                    "sleep_quality_score": -0.05
                },
                "base_offset": -0.05, "icon": "❤️"
            },
            "Cancer Risk": {
                "weights": {
                    "genetic_risk_score": 0.30, "family_history_score": 0.25,
                    "age": 0.15, "stress_level": 0.10,
                    "physical_activity_level": -0.10, "bmi": 0.10
                },
                "base_offset": -0.10, "icon": "🔬"
            },
            "Neurological Risk": {
                "weights": {
                    "sleep_quality_score": -0.22, "stress_level": 0.25,
                    "screen_time_hours": 0.18, "age": 0.15,
                    "physical_activity_level": -0.10, "hydration_index": -0.10
                },
                "base_offset": -0.08, "icon": "🧠"
            }
        }

        # Known mutation patterns for detection
        self.mutation_patterns = [
            {"pattern": "CGT", "disease": "Metabolic Disorder", "significance": "Pathogenic", "type": "SNP"},
            {"pattern": "GGA", "disease": "Oncogenic Marker", "significance": "Pathogenic", "type": "Insertion"},
            {"pattern": "TTA", "disease": "Cardiovascular", "significance": "Likely Pathogenic", "type": "SNP"},
            {"pattern": "AGTCCC", "disease": "RET Proto-oncogene", "significance": "Pathogenic", "type": "Frameshift"},
            {"pattern": "GCTAGC", "disease": "Restriction Site (NheI)", "significance": "Benign", "type": "Recognition"},
            {"pattern": "CCGG", "disease": "Epigenetic Marker", "significance": "VUS", "type": "CpG Island"},
        ]

        # Normalization ranges
        self.feature_ranges = {
            "age": (0, 120), "bmi": (10, 60),
            "systolic_bp_proxy": (70, 200), "diastolic_bp_proxy": (40, 130),
            "physical_activity_level": (0, 10), "sleep_quality_score": (0, 10),
            "stress_level": (0, 10), "dietary_glycemic_index_avg": (0, 100),
            "family_history_score": (0, 1), "previous_fasting_glucose_proxy": (0, 200),
            "hydration_index": (0, 1), "screen_time_hours": (0, 24),
            "genetic_risk_score": (0, 1)
        }

    def _initialize_xgb(self):
        model = xgb.XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.1)
        X_dummy = np.random.rand(100, len(self.feature_names))
        y_dummy = np.random.randint(0, 2, 100)
        model.fit(X_dummy, y_dummy)
        return model

    def calculate_grs(self, snp_data: Dict[str, str]) -> float:
        score = 0.0
        total_variants = 0
        for snp, allele in snp_data.items():
            if snp in self.snp_weights:
                allele_score = 0
                if "T" in allele: allele_score += 1
                if allele == "TT": allele_score = 2
                score += allele_score * self.snp_weights[snp]
                total_variants += 1
        return min(score / 1.5, 1.0) if total_variants > 0 else 0.5

    def analyze_ret_sequence(self, sequence: str) -> float:
        if not sequence: return 0.0
        risk_score = 0.0
        seq_upper = sequence.upper()
        if "TGC" in seq_upper and "CGC" in seq_upper: risk_score += 0.4
        if "ATG" in seq_upper and "ACG" in seq_upper: risk_score += 0.5
        if "AGTCCCGCGACC" in seq_upper: risk_score += 0.1
        return min(risk_score, 0.9)

    def detect_mutations(self, sequence: str) -> List[Dict]:
        """Detect mutations in DNA sequence for visualization."""
        if not sequence: return []
        mutations = []
        seq_upper = sequence.upper().replace('\n', '').replace('\r', '').replace(' ', '')
        if seq_upper.startswith('>'):
            lines = sequence.strip().split('\n')
            seq_upper = ''.join(l.strip().upper() for l in lines if not l.startswith('>'))
        for mp in self.mutation_patterns:
            pattern = mp["pattern"]
            start = 0
            while True:
                pos = seq_upper.find(pattern, start)
                if pos == -1: break
                mutations.append({
                    "position": pos, "length": len(pattern), "pattern": pattern,
                    "disease": mp["disease"], "significance": mp["significance"], "type": mp["type"]
                })
                start = pos + 1
        mutations.sort(key=lambda x: x["position"])
        return mutations

    def _normalize_feature(self, name: str, value: float) -> float:
        if name in self.feature_ranges:
            min_v, max_v = self.feature_ranges[name]
            return (value - min_v) / (max_v - min_v) if max_v > min_v else 0.5
        return value

    def preprocess(self, data: Dict[str, Any]) -> np.ndarray:
        snp_data = data.get("dna_data", {}) or {}
        raw_seq = data.get("raw_dna_sequence", "") or ""
        grs = self.calculate_grs(snp_data)
        ret_risk = self.analyze_ret_sequence(raw_seq)
        combined_genomic_risk = min(grs + ret_risk, 1.0)
        data_copy = data.copy()
        data_copy["genetic_risk_score"] = combined_genomic_risk
        values = [data_copy.get(f, 0.0) for f in self.feature_names]
        values = [0.0 if v is None else v for v in values]
        return np.array(values).reshape(1, -1)

    def predict(self, input_data: Dict[str, Any]) -> Tuple[float, float, List[Dict[str, Any]]]:
        """Original single-disease prediction (backward compat)."""
        X = self.preprocess(input_data)
        xgb_prob = self.xgb_model.predict_proba(X)[0][1]
        self.nn_model.eval()
        with torch.no_grad():
            nn_prob = self.nn_model(torch.FloatTensor(X)).item()
        final_score = (0.5 * xgb_prob) + (0.3 * nn_prob) + (0.2 * X[0][-1])
        has_dna = input_data.get("dna_data") is not None
        variance = abs(xgb_prob - nn_prob)
        confidence = min(max(0.95 - variance, 0.70) + (0.05 if has_dna else 0), 1.0)
        explainer = shap.TreeExplainer(self.xgb_model)
        shap_values = explainer.shap_values(X)
        feature_importance = sorted([
            {"feature_name": f, "impact": float(shap_values[0][i])}
            for i, f in enumerate(self.feature_names)
        ], key=lambda x: abs(x['impact']), reverse=True)[:5]
        return float(final_score), float(confidence), feature_importance

    def diagnose(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Full multi-disease diagnosis with explainability."""
        X = self.preprocess(input_data)
        xgb_prob = self.xgb_model.predict_proba(X)[0][1]
        self.nn_model.eval()
        with torch.no_grad():
            nn_prob = self.nn_model(torch.FloatTensor(X)).item()
        base_score = (0.5 * xgb_prob) + (0.3 * nn_prob) + (0.2 * X[0][-1])

        # Multi-disease scoring
        diseases = []
        for name, profile in self.disease_profiles.items():
            score = base_score + profile["base_offset"]
            for feat, weight in profile["weights"].items():
                raw = input_data.get(feat, 0.0) or 0.0
                score += weight * self._normalize_feature(feat, raw) * 0.3
            score = max(0.05, min(0.95, score))
            diseases.append({
                "disease": name, "risk_score": round(score, 4),
                "risk_level": self.get_risk_level(score), "icon": profile["icon"]
            })
        diseases.sort(key=lambda x: x["risk_score"], reverse=True)

        # SHAP
        explainer = shap.TreeExplainer(self.xgb_model)
        shap_values = explainer.shap_values(X)
        features = sorted([
            {"feature_name": f, "impact": float(shap_values[0][i])}
            for i, f in enumerate(self.feature_names)
        ], key=lambda x: abs(x['impact']), reverse=True)[:6]

        # Confidence
        has_dna = bool(input_data.get("dna_data") or input_data.get("raw_dna_sequence"))
        confidence = min(max(0.95 - abs(xgb_prob - nn_prob), 0.70) + (0.05 if has_dna else 0), 1.0)

        # Mutations
        raw_seq = input_data.get("raw_dna_sequence", "") or ""
        mutations = self.detect_mutations(raw_seq)
        clean_seq = ""
        if raw_seq:
            lines = raw_seq.strip().split('\n')
            clean_seq = ''.join(l.strip() for l in lines if not l.startswith('>'))[:500]

        # Reasons
        reasons = self._generate_reasons(input_data, diseases, mutations, features)
        primary = diseases[0]

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "primary_diagnosis": primary["disease"],
            "primary_risk_score": primary["risk_score"],
            "primary_risk_level": primary["risk_level"],
            "confidence_score": round(confidence, 4),
            "diseases": diseases,
            "mutations": mutations,
            "dna_sequence": clean_seq,
            "reasons": reasons,
            "top_features": features,
            "recommendation": self.get_recommendation(primary["risk_score"], features),
            "model_version": "v2.0.0-multi-disease-ensemble"
        }

    def _generate_reasons(self, data, diseases, mutations, features):
        reasons = []
        bmi = data.get("bmi", 0)
        if bmi and bmi > 25:
            sev = "overweight" if bmi < 30 else "obese range"
            reasons.append(f"BMI of {bmi} is in the {sev} category (normal: 18.5–24.9)")
        sys_bp = data.get("systolic_bp_proxy", 0)
        if sys_bp and sys_bp > 130:
            reasons.append(f"Systolic BP of {sys_bp} mmHg indicates elevated blood pressure")
        dia_bp = data.get("diastolic_bp_proxy", 0)
        if dia_bp and dia_bp > 85:
            reasons.append(f"Diastolic BP of {dia_bp} mmHg above optimal range")
        stress = data.get("stress_level", 0)
        if stress and stress > 6:
            reasons.append(f"Stress level {stress}/10 significantly elevated")
        sleep = data.get("sleep_quality_score", 10)
        if sleep is not None and sleep < 5:
            reasons.append(f"Sleep quality {sleep}/10 below optimal")
        age = data.get("age", 0)
        if age and age > 45:
            reasons.append(f"Age {age} increases baseline risk for chronic conditions")
        fh = data.get("family_history_score", 0)
        if fh and fh > 0.6:
            reasons.append("Significant family history of chronic disease")
        pathogenic = [m for m in mutations if m["significance"] == "Pathogenic"]
        if pathogenic:
            pats = [m["pattern"] for m in pathogenic[:3]]
            reasons.append(f"{len(pathogenic)} pathogenic mutation(s) detected: {', '.join(pats)}")
        vus = [m for m in mutations if m["significance"] == "VUS"]
        if vus:
            reasons.append(f"{len(vus)} variant(s) of uncertain significance (VUS) found")
        snp_data = data.get("dna_data", {}) or {}
        for snp_id, allele in snp_data.items():
            if snp_id == "rs7903146" and "T" in allele:
                reasons.append(f"SNP {snp_id} ({allele}) — TCF7L2 variant, Type 2 Diabetes risk")
        gi = data.get("dietary_glycemic_index_avg", 0)
        if gi and gi > 70:
            reasons.append(f"Dietary glycemic index {gi} is high — increases diabetes risk")
        if not reasons:
            reasons.append("All biomarkers within normal ranges — baseline risk applied")
        if features:
            t = features[0]
            d = "increases" if t["impact"] > 0 else "decreases"
            reasons.append(f"AI model: '{t['feature_name'].replace('_',' ')}' is the strongest {d} factor")
        return reasons

    def get_risk_level(self, score: float) -> str:
        if score < 0.3: return "Low"
        if score < 0.7: return "Moderate"
        return "High"

    def get_recommendation(self, score: float, top_features: List[Dict]) -> str:
        top_f = top_features[0]['feature_name'].replace("_", " ") if top_features else "unknown"
        if score < 0.3:
            return "Your overall risk profile is minimal. Continue maintaining a healthy lifestyle with regular check-ups."
        if score < 0.7:
            return f"Moderate risk detected, primarily influenced by {top_f}. Schedule a consultation with your healthcare provider."
        return f"Elevated risk detected with significant contribution from {top_f}. Immediate consultation with a medical professional is strongly advised."
