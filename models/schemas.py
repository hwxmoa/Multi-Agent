"""
数据模型定义
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum

class RiskLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class ClauseCategory(str, Enum):
    FINANCIAL = "financial"
    DATA_SECURITY = "data_security"
    PERFORMANCE = "performance"
    LIABILITY = "liability"
    OTHER = "other"

class ClauseInfo(BaseModel):
    """条款信息"""
    clause_id: str = Field(description="条款唯一标识")
    section: str = Field(description="所属章节")
    title: str = Field(description="条款标题")
    content: str = Field(description="条款原文")
    page_number: int = Field(description="页码", default=0)
    category: ClauseCategory = Field(description="条款分类")

class ExtractedEntity(BaseModel):
    """抽取的关键实体"""
    entity_type: str = Field(description="实体类型: amount, date, condition, party")
    value: Any = Field(description="实体值")
    context: str = Field(description="上下文")
    clause_id: str = Field(description="所属条款ID")
    confidence: float = Field(description="置信度", ge=0, le=1)

class RiskAssessment(BaseModel):
    """风险评估"""
    clause_id: str
    category: ClauseCategory
    risk_level: RiskLevel
    deviation_score: float = Field(description="偏离度分数 0-1", ge=0, le=1)
    matched_rule: str = Field(description="匹配的规则")
    reasoning: str = Field(description="推理过程")
    reference_cases: List[Dict] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)

class ConflictResult(BaseModel):
    """冲突检测结果"""
    conflict_id: str
    clause_a_id: str
    clause_b_id: str
    conflict_type: str
    description: str
    severity: RiskLevel
    resolution_suggestion: str

class QuestionResult(BaseModel):
    """质疑Agent生成的问题"""
    question_id: str
    clause_id: str
    question_type: str
    question: str
    context: str
    suggested_clarification: str

class RiskSummary(BaseModel):
    """风险摘要"""
    document_id: str
    document_name: str
    review_timestamp: datetime = Field(default_factory=datetime.now)
    total_clauses: int = 0
    risk_statistics: Dict[str, int] = Field(default_factory=dict)
    high_risk_clauses: List[RiskAssessment] = Field(default_factory=list)
    top_conflicts: List[ConflictResult] = Field(default_factory=list)
    pending_questions: List[QuestionResult] = Field(default_factory=list)
    overall_risk_score: float = Field(ge=0, le=1, default=0.0)
    executive_summary: str = ""
    risk_clause_map: Dict[str, List[str]] = Field(default_factory=dict)

class ReviewRequest(BaseModel):
    """审查请求"""
    document_id: Optional[str] = None
    file_path: str
    review_type: str = "full"

class VerificationRecord(BaseModel):
    """闭环验证记录"""
    document_id: str
    original_assessment: Dict
    human_review: Dict
    match_result: bool
    feedback_incorporated: bool
    rule_updates: List[Dict]
    reviewed_by: str
    review_date: datetime