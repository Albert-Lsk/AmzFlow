"""
models.py - 数据模型定义
定义 API 请求和响应的数据结构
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
    price: Union[str, float, int]
    rating: Union[str, float]
    review_count: Union[str, int]
    image_url: str
    product_url: str
    description: str
    features: List[str]

    @field_validator("price", mode="before")
    @classmethod
    def validate_price(cls, value):
        if value is None:
            return "N/A"
        return str(value)

    @field_validator("rating", mode="before")
    @classmethod
    def validate_rating(cls, value):
        if value is None:
            return "N/A"
        return str(value)

    @field_validator("review_count", mode="before")
    @classmethod
    def validate_review_count(cls, value):
        if value is None:
            return "N/A"
        return str(value)


class CompetitorRequest(BaseModel):
    """
    竞品请求模型
    定义 API 请求参数
    """
    keyword: str = Field(min_length=1)
    num_competitors: Optional[int] = Field(default=3, ge=1, le=10)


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


class ImageBriefRequest(BaseModel):
    """
    图片 brief 生成请求
    """
    record_id: str = Field(min_length=1)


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
    proof_hint: str = ""
    scenario: str = ""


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


class ImageBriefCard(BaseModel):
    """
    单张图片 brief 卡片
    """
    slot: str
    objective: str
    headline: str
    subheadline: str
    visual_focus: str
    must_show: List[str]
    overlays: List[str]
    avoid: List[str]


class ImageBriefContent(BaseModel):
    """
    图片工作流 v1 brief
    """
    brief_title: str
    product_focus: str
    visual_direction: str
    asset_notes: List[str]
    cards: List[ImageBriefCard]


class ImageBriefMeta(BaseModel):
    """
    图片 brief 结果元数据
    """
    record_id: str
    source_listings_file: str
    source_copy_file: Optional[str] = None
    output_file: str
    generated_at: str
    mode: str = "template"


class ImageBriefResponse(BaseModel):
    """
    图片 brief 响应
    """
    brief: ImageBriefContent
    meta: ImageBriefMeta


class CompetitorResponse(BaseModel):
    """
    竞品响应模型
    定义 API 响应结构
    """
    input_mode: Literal["keyword", "asin"] = "keyword"
    target_product: Optional[Competitor] = None
    competitors: List[Competitor]
    meta: Optional[SearchResultMeta] = None


class SearchHistoryItem(BaseModel):
    """
    搜索历史条目
    """
    record_id: str
    keyword: str
    saved_at: str
    input_mode: Literal["keyword", "asin"]
    target_asin: Optional[str] = None
    total_competitors: int = 0
    listings_file: str
    output_file: str
    has_copy: bool = False
    copy_output_file: Optional[str] = None
    copy_style: Optional[str] = None
    copy_generated_at: Optional[str] = None
    title_preview: Optional[str] = None


class SearchHistoryResponse(BaseModel):
    """
    搜索历史列表响应
    """
    items: List[SearchHistoryItem]


class HistoryRecordResponse(BaseModel):
    """
    历史记录详情响应
    """
    model_config = ConfigDict(populate_by_name=True)

    search: CompetitorResponse
    copy_content: Optional[CopyContent] = Field(default=None, alias="copy", serialization_alias="copy")
    copy_meta: Optional[CopyMeta] = None
    image_brief: Optional[ImageBriefContent] = None
    image_meta: Optional[ImageBriefMeta] = None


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
