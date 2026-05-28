"""
分页工具模块
提供统一的分页功能
"""

from typing import Generic, TypeVar, List
from pydantic import BaseModel

T = TypeVar('T')


class PageRequest(BaseModel):
    """分页请求参数"""
    page: int = 1  # 页码，从1开始
    page_size: int = 20  # 每页数量

    def offset(self) -> int:
        """计算偏移量"""
        return (self.page - 1) * self.page_size

    def limit(self) -> int:
        """获取限制数量"""
        return self.page_size


class PageResponse(BaseModel, Generic[T]):
    """分页响应"""
    items: List[T]  # 当前页数据
    total: int  # 总记录数
    page: int  # 当前页码
    page_size: int  # 每页数量
    total_pages: int  # 总页数
    has_next: bool  # 是否有下一页
    has_prev: bool  # 是否有上一页

    @classmethod
    def create(cls, items: List[T], total: int, page: int, page_size: int) -> "PageResponse[T]":
        """创建分页响应"""
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        )
