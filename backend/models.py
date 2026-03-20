"""
models.py - 数据模型定义
定义API请求和响应的数据结构
"""
from typing import Any, List, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

class Competitor(BaseModel):
    """
    竞品数据模型
    用于表示单个竞品的完整信息
    """
    id: int
    title: str
    price: Union[str, float, int]  # 价格可能是字符串或数字
    rating: Union[str, float]  # 评分，如 "4.2" 或 4.2
    review_count: Union[str, int]  # 评论数，如 "1,234" 或 1234
    image_url: str  # 产品主图URL
    product_url: str  # 产品页面URL
    description: str  # 产品描述
    features: List[str]  # 产品特点列表（Bullet Points）

    @field_validator('price', mode='before')
    @classmethod
    def validate_price(cls, v):
        if v is None:
            return "N/A"
        return str(v)

    @field_validator('rating', mode='before')
    @classmethod
    def validate_rating(cls, v):
        if v is None:
            return "N/A"
        return str(v)

    @field_validator('review_count', mode='before')
    @classmethod
    def validate_review_count(cls, v):
        if v is None:
            return "N/A"
        return str(v)

class CompetitorRequest(BaseModel):
    """
    竞品请求模型
    定义API请求参数
    """
    keyword: str = Field(min_length=1)  # 搜索关键词
    num_competitors: Optional[int] = Field(default=3, ge=1, le=10)  # 竞品数量，限制范围

class SearchResultMeta(BaseModel):
    """
    搜索结果落盘元数据
    """
    record_id: str
    keyword: str
    saved_at: str
    num_competitors: int
    input_mode: Literal["keyword", "asin"]
    target_asin: Optional[str] = None
    total_competitors: int = 0
    listings_file: str
    output_file: str


class CopyRequest(BaseModel):
    """
    文案生成请求
    """
    record_id: str = Field(min_length=1)
    style: Literal["balanced", "conversion", "feature", "premium"] = "balanced"


class CopyMeta(BaseModel):
    """
    文案结果元数据
    """
    record_id: str
    source_listings_file: str
    output_file: str
    generated_at: str
    mode: str = "template"
    style: str = "balanced"
    input_mode: str = "keyword_cluster"


class CopyBullet(BaseModel):
    """
    结构化 Bullet
    """
    heading: str
    body: str


class CopyContent(BaseModel):
    """
    规则版文案结果
    """
    style: str
    style_label: str
    input_mode: str
    amazon_title: str
    title_options: List[str]
    hero_hook: str
    target_audience: str
    positioning: str
    key_angles: List[str]
    bullets: List[CopyBullet]
    description_paragraph: str
    search_term_seeds: List[str]
    differentiation_notes: List[str]
    proof_points: List[str]
    cta: str


class CopyResponse(BaseModel):
    """
    文案生成响应
    """
    model_config = ConfigDict(populate_by_name=True)

    copy_content: CopyContent = Field(alias="copy", serialization_alias="copy")
    meta: CopyMeta


class CompetitorResponse(BaseModel):
    """
    竞品响应模型
    定义API响应结构
    """
    input_mode: Literal["keyword", "asin"] = "keyword"
    target_product: Optional[Competitor] = None
    competitors: List[Competitor]  # 竞品列表
    meta: Optional[SearchResultMeta] = None


class ErrorDetail(BaseModel):
    """
    统一错误对象
    """
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """
    统一错误响应
    """
    error: ErrorDetail

class HealthCheck(BaseModel):
    """
    健康检查响应模型
    """
    status: str = "ok"
