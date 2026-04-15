from sqlalchemy import Column, Integer, String, Float, Text, DateTime, UniqueConstraint, Index
from sqlalchemy.sql import func
from app.db.database import Base


class DnaData(Base):
    """Stores cleaned DNA sequences with computed metrics."""
    __tablename__ = "dna_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sequence = Column(Text, nullable=False)
    sequence_hash = Column(String(64), nullable=False, unique=True, index=True)
    length = Column(Integer, nullable=False)
    gc_content = Column(Float, nullable=False)
    source = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<DnaData(id={self.id}, len={self.length}, gc={self.gc_content:.2f})>"


class DiseaseData(Base):
    """Maps DNA patterns to diseases for prediction."""
    __tablename__ = "disease_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pattern = Column(String(100), nullable=False)
    disease = Column(String(255), nullable=False)
    risk_level = Column(String(50), nullable=False, default="Moderate")
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint('pattern', 'disease', name='uq_pattern_disease'),
        Index('idx_pattern', 'pattern'),
    )

    def __repr__(self):
        return f"<DiseaseData(pattern={self.pattern}, disease={self.disease})>"


class AnalysisResult(Base):
    """Stores analysis results for patient history."""
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_name = Column(String(255), nullable=True)
    primary_diagnosis = Column(String(255), nullable=False)
    primary_risk_score = Column(Float, nullable=False)
    confidence_score = Column(Float, nullable=False)
    diseases_json = Column(Text, nullable=True)
    reasons_json = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<AnalysisResult(id={self.id}, diag={self.primary_diagnosis})>"
