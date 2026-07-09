from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from crud import favorite

from models.users import User
from schemas.favorite import FavoriteAddRequest
from utils.auth import get_current_user

router = APIRouter(prefix="/api/favorite", tags=["favorite"])


@router.get("/check")
async def check_favorite(news_id: int = Query(..., alias="newsId"),
                         user: User = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    # 验证用户是否登录 -> 检查用户是否收藏新闻
    is_favorite = await favorite.is_news_favorite(db, user.id, news_id)
    return {
        "code": 200,
        "message": "收藏成功",
        "data": {"isFavorite": is_favorite}
    }


@router.post("/add")
async def add_favorite(data: FavoriteAddRequest,
                       user: User = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    # 验证用户是否登录 -> 添加收藏 -> 响应结果
    result = await favorite.add_news_favorite(db, user.id, data.news_id)

    return {
        "code": 200,
        "message": "收藏成功",
        "data": {
            "id": result.id,
            "userId": result.user_id,
            "newsId": result.news_id,
            "createTime": result.created_at
        }
    }


@router.delete("/remove")
async def remove_favorite(news_id: int = Query(..., alias="newsId"),
                          user: User = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    # 验证用户是否登录 -> 删除收藏的新闻 -> 检查命中数量>0
    result = await favorite.remove_news_favorite(db, user.id, news_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="收藏记录不存在")
    return {
        "code": 200,
        "message": "取消收藏成功",
    }


@router.get("/list")
async def get_favorite_list(
            page: int = Query(1, ge=1),
            page_size: int = Query(10, ge=1, le=100, alias="pageSize"),
            user: User = Depends(get_current_user),
            db: AsyncSession = Depends(get_db)):
    rows, total = await favorite.get_favorites_list(db, user.id, page, page_size)
    favorite_list = [{
        **news.__dict__,
        "favorite_time": favorite_time,
        "favorite_id": favorite_id
    } for news, favorite_time, favorite_id in rows]
    has_more = total > page * page_size
    return {
        "code": 200,
        "message": "获取收藏列表成功",
        "data": {
            "list": [{
                "id": item.get("id"),
                "title": item.get("title"),
                "description": item.get("description", ""),
                "image": item.get("image", ""),
                "author": item.get("author", ""),
                "publishTime": item.get("publish_time"),
                "categoryId": item.get("category_id"),
                "views": item.get("views", 0),
                "favoriteTime": item.get("favorite_time")
            } for item in favorite_list],
            "total": total,
            "hasMore": has_more
        }
    }


@router.delete("/clear")
async def clear_favorite(
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):
    # 验证用户是否登录 -> 清空收藏的新闻
    count = await favorite.remove_all_favorites(db,user.id)
    return {
      "code": 200,
      "message": f"成功删除{count}条收藏记录",
    }
