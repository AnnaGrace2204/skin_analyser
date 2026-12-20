from pydantic import BaseModel, Field
from typing import List, Optional


class SkinHealthScore(BaseModel):
    score: int = Field(..., ge=0, le=100)
    explanation: str


class AcneInfo(BaseModel):
    severity: str      # none | mild | moderate | severe
    types: List[str]   # comedonal | inflammatory | cystic | hormonal
    locations: List[str]


class PigmentationInfo(BaseModel):
    present: bool
    severity: str      # none | mild | moderate | significant
    locations: List[str]


class UnderEyeInfo(BaseModel):
    dark_circles: str  # none | mild | moderate | significant
    puffiness: str     # none | mild | moderate | significant


class SkinMetrics(BaseModel):
    skin_type: str              # oily | dry | combination | normal | sensitive
    hydration: str              # low | moderate | good | excellent
    acne: AcneInfo
    pigmentation: PigmentationInfo
    pore_visibility: str        # minimal | moderate | enlarged | very enlarged
    fine_lines: str             # none | early signs | moderate | significant
    redness: str                # none | mild | moderate | significant
    skin_tone: str              # even | slightly uneven | uneven | very uneven
    under_eye: UnderEyeInfo


class RoutineStep(BaseModel):
    step: str
    recommendation: str
    reason: str


class ProductRecommendation(BaseModel):
    category: str
    key_ingredients: List[str]
    suggested_brands: List[str]
    notes: str


class SkinAnalysisResult(BaseModel):
    skin_overview: str
    skin_health_score: SkinHealthScore
    skin_metrics: SkinMetrics
    positives: List[str]
    improvements: List[str]
    morning_routine: List[RoutineStep]
    night_routine: List[RoutineStep]
    recommended_products: List[ProductRecommendation]
    healthy_skin_tips: List[str]
    dermatologist_note: str
    disclaimer: str


class AnalysisResponse(BaseModel):
    success: bool
    data: Optional[SkinAnalysisResult] = None
    error: Optional[str] = None
