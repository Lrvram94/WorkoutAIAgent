"""Configuration loader and schema definitions."""

from pathlib import Path
from typing import Optional, Dict, Any
import yaml
from pydantic import BaseModel


class AthleteConfig(BaseModel):
    name: str
    age: int
    gender: str


class TrainingConfig(BaseModel):
    available_days: list[str]
    equipment: list[str]
    split: str = "PPL"
    goals: list[str]
    estimated_1rm: Optional[Dict[str, float]] = None


class DataConfig(BaseModel):
    source: str = "sqlite"
    google_sheets: Optional[Dict[str, Any]] = None
    csv_path: str = "data/workout_log.csv"
    sqlite_path: Optional[str] = None


class LLMConfig(BaseModel):
    provider: str = "openai"
    model: str = "gpt-4"
    api_key_env: str = "OPENAI_API_KEY"
    temperature: float = 0.7


class AutomationConfig(BaseModel):
    enabled: bool = True
    review_day: str = "Sunday"
    review_time: str = "09:00"
    notify_via: str = "github"
    github_issue: bool = True


class SafetyConfig(BaseModel):
    medical_keywords: list[str] = []
    nutrition_keywords: list[str] = []
    deload_on: Optional[list[Dict[str, Any]]] = None


class Config(BaseModel):
    athlete: AthleteConfig
    training: TrainingConfig
    data: DataConfig
    llm: LLMConfig
    automation: AutomationConfig
    safety: SafetyConfig


def load_config(config_path: str = "config/config.yaml") -> Config:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Config file not found: {config_path}\n"
            "Copy config/config.example.yaml to config/config.yaml and fill in your details."
        )

    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    return Config(**data)
