# [OWNER: M4] Pydantic Schemas cho AI Model B (Food) & AI Model C (Readiness)
from pydantic import BaseModel, Field


class DetectedFoodItem(BaseModel):
    class_code: str
    name_vi: str
    confidence: float
    bbox_norm: list[float]
    estimated_grams: float
    calories: float
    calories_min: int = 0
    calories_max: int = 0
    calories_range_label: str = "0 kcal"
    protein_g: float
    carbs_g: float
    fat_g: float


class TotalNutritionSummary(BaseModel):
    calories: float
    calories_min: int = 0
    calories_max: int = 0
    calories_range_label: str = "0 kcal"
    protein_g: float
    carbs_g: float
    fat_g: float


class FoodAnalyzeResponse(BaseModel):
    inference_time_ms: int
    model_version: str
    detected_items: list[DetectedFoodItem]
    total_nutrition: TotalNutritionSummary
    disclaimer: str
    unmatched_items: list[str] = Field(default_factory=list)


class FoodIngredientInput(BaseModel):
    name: str = ""
    class_code: str | None = None
    amount: float | None = Field(default=None, gt=0, le=5000)
    unit: str = "g"


class FoodTextAnalyzeRequest(BaseModel):
    dish_name: str = ""
    ingredients_text: str = ""
    ingredients: list[FoodIngredientInput] = Field(default_factory=list)
    meal_type: str = "LUNCH"


class FoodCatalogItemResponse(BaseModel):
    class_code: str
    name_vi: str
    kcal_per_100g: float
    protein_per_100g: float
    carbs_per_100g: float
    fat_per_100g: float
    default_serving_g: float
    unit_label: str
    category: str  # FOOD | DRINK | INGREDIENT


class FoodCatalogSearchResponse(BaseModel):
    items: list[FoodCatalogItemResponse]
    total: int


class FoodModelInfoResponse(BaseModel):
    available: bool
    backend: str  # onnxruntime | ultralytics | stub
    model_version: str
    model_file: str | None = None
    imgsz: int
    conf_threshold: float
    iou_threshold: float
    cross_class_iou_threshold: float
    supported_classes: list[str]
    catalog_size: int
    stub_fallback_enabled: bool


class WeightRecommendation(BaseModel):
    exercise_code: str
    exercise_name_vi: str | None = None
    action: str  # INCREASE | MAINTAIN | DELOAD
    recommended_weight_kg: float
    recommended_reps: str
    reason: str


class ReadinessAndOverloadResponse(BaseModel):
    target_date: str
    model_version: str
    readiness_score: float
    readiness_level: str  # READY | MODERATE | REST_RECOMMENDED
    insights: list[str]
    muscle_fatigue_map: dict[str, float]
    weight_recommendations: list[WeightRecommendation]
    disclaimer: str
