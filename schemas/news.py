from typing import Optional, List

from pydantic import BaseModel, Field, ConfigDict
from schemas.base import NewsItemBase


class RelatedNewsResponse(BaseModel):
    """
    相关新闻响应
    """
    id: int
    title: str
    image: Optional[str] = None
    views: int

    model_config = ConfigDict(
        from_attributes=True
    )


class NewsDetailResponse(NewsItemBase):
    """
    相关新闻详情响应
    """
    content: str  # 新增：新闻内容
    related_news: List[RelatedNewsResponse] = Field(default_factory=list, alias="relatedNews")  # 新增相关新闻

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )
