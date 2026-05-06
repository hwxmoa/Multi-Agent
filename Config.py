"""
合规审查系统配置文件
"""
import os
from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """系统配置"""

    # OpenAI API配置
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "your-api-key-here")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview")
    embedding_model: str = "text-embedding-3-small"

    # 向量数据库配置
    chroma_persist_directory: str = "./chroma_db"

    # 文档处理配置
    max_document_size_mb: int = 50
    supported_formats: List[str] = [".pdf", ".docx", ".doc", ".txt"]

    # 风险规则配置
    high_risk_threshold: float = 0.7
    medium_risk_threshold: float = 0.4

    # 闭环验证配置
    verification_sample_rate: float = 0.1

    class Config:
        env_file = ".env"


settings = Settings()

# 风险规则库
RISK_RULES = {
    "financial": {
        "name": "财务条款",
        "rules": [
            {
                "field": "payment_terms",
                "standard": "Net 30 days",
                "max_deviation_days": 15,
                "risk_weights": {"high": 0.8, "medium": 0.5}
            },
            {
                "field": "penalty_rate",
                "standard": "0.05%/day",
                "max_deviation_rate": 0.02,
                "risk_weights": {"high": 0.7, "medium": 0.4}
            },
            {
                "field": "currency_clause",
                "standard": "Fixed rate or fluctuation ≤2%",
                "risk_weights": {"high": 0.6, "medium": 0.3}
            }
        ]
    },
    "data_security": {
        "name": "数据安全",
        "rules": [
            {
                "field": "data_retention_period",
                "standard": "≤7 years",
                "max_retention_years": 7,
                "risk_weights": {"high": 0.9, "medium": 0.6}
            },
            {
                "field": "cross_border_transfer",
                "standard": "Explicit consent required",
                "risk_weights": {"high": 0.85, "medium": 0.5}
            },
            {
                "field": "encryption_standard",
                "standard": "AES-256 or equivalent",
                "risk_weights": {"high": 0.75, "medium": 0.45}
            },
            {
                "field": "breach_notification",
                "standard": "Within 72 hours",
                "max_hours": 72,
                "risk_weights": {"high": 0.9, "medium": 0.6}
            }
        ]
    },
    "performance": {
        "name": "履约时间",
        "rules": [
            {
                "field": "delivery_timeline",
                "standard": "Fixed date with ≤5 days tolerance",
                "max_tolerance_days": 5,
                "risk_weights": {"high": 0.6, "medium": 0.35}
            },
            {
                "field": "grace_period",
                "standard": "15-30 days",
                "min_days": 15,
                "max_days": 30,
                "risk_weights": {"high": 0.5, "medium": 0.3}
            },
            {
                "field": "termination_notice",
                "standard": "30-90 days",
                "min_days": 30,
                "max_days": 90,
                "risk_weights": {"high": 0.55, "medium": 0.35}
            }
        ]
    },
    "liability": {
        "name": "责任条款",
        "rules": [
            {
                "field": "liability_cap",
                "standard": "≤12 months fees or contract value",
                "risk_weights": {"high": 0.8, "medium": 0.5}
            },
            {
                "field": "indemnification_scope",
                "standard": "Third-party claims only",
                "risk_weights": {"high": 0.75, "medium": 0.45}
            },
            {
                "field": "force_majeure",
                "standard": "Specific events with mitigation duty",
                "risk_weights": {"high": 0.5, "medium": 0.3}
            }
        ]
    }
}

# 模糊词汇库
VAGUE_TERMS = [
    "合理努力", "reasonable efforts", "best efforts", "尽最大努力",
    "及时", "timely", "promptly", "as soon as possible",
    "重大", "material", "substantial", "significant",
    "适当", "appropriate", "adequate", "suitable",
    "合理", "reasonable", "fair",
    "通常", "usual", "customary",
    "不时", "from time to time",
    "必要", "necessary", "required"
]