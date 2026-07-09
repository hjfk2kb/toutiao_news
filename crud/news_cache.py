from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from cache.news_cache import get_cached_categories, set_cached_categories, get_cache_news_list, set_cache_news_list, \
    get_cache_news_detail, cache_news_details, get_cache_related_news
from models.news import Category, News
from schemas.base import NewsItemBase
from schemas.news import NewsDetailResponse, RelatedNewsResponse


async def get_categories(db: AsyncSession, skip: int = 0, limit: int = 100):
    # 先从缓存中获取数据
    cached_categories = await get_cached_categories()
    if cached_categories:
        return cached_categories

    stmt = select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    categories = result.scalars().all()

    # 写入缓存
    if categories:
        categories = jsonable_encoder(categories)  # orm对象 变成 列表、字典...
        await set_cached_categories(categories)

    # 返回数据
    return categories


async def get_news_list(db: AsyncSession, category_id: int, skip: int = 0, limit: int = 10):
    # 先从缓存中获取数据
    page = skip // limit + 1 # 页码 = 跳过的数量 // 每页数量 + 1
    category_list = await get_cache_news_list(category_id, page, limit) # 缓存数据为 json
    if category_list:
        return [News(**item) for item in category_list]  # 要的是orm

    # 查询的是指定分类下的所有新闻
    stmt = select(News).where(News.category_id == category_id).offset(skip).limit(limit)
    result = await db.execute(stmt)
    news_list = result.scalars().all()

    # 写入缓存
    if news_list:
        # # 把orm对象 变成 字典...
        # news_list = jsonable_encoder(news_list)
        # ORM 转成 Pydantic ， 再转成 字典
        #by_alias=False 不用别名 这是后端
        news_data = [NewsItemBase.model_validate(item).model_dump(mode="json",by_alias=False) for item in news_list]
        await set_cache_news_list(category_id, page, limit, news_data)

    # 返回数据
    return news_list


async def get_news_count(db: AsyncSession, category_id: int):
    # 查询的是指定分类下的所有新闻数量
    stmt = select(func.count(News.id)).where(News.category_id == category_id)
    result = await db.execute(stmt)
    # return result.scalar() #也可以
    return result.scalar_one()  # 只能有一个结果，否则报错


async def get_news_detail(db: AsyncSession, news_id: int):
    # 先从缓存中获取数据
    cached_news = await get_cache_news_detail(news_id)
    if cached_news:
        return News(**cached_news)

    # 获取指定id分类下的新闻详情
    stmt = select(News).where(News.id == news_id)
    result = await db.execute(stmt)
    news = result.scalar_one_or_none()

    # 写入缓存
    if news:
        news_dict = NewsDetailResponse.model_validate(news).model_dump(mode="json",by_alias=False,exclude={'related_news'})
        await cache_news_details(news_id, news_dict)

    # 返回数据
    return news



async def increase_news_views(db: AsyncSession, news_id: int):
    # 使浏览量每次查看完新闻+1
    stmt = update(News).where(News.id == news_id).values(views=News.views + 1)
    result = await db.execute(stmt)
    await db.commit()
    # 数据库的更新操作 -> 检查数据库是否真的命中了数据
    return result.rowcount > 0


async def get_related_news(db: AsyncSession, news_id: int, category_id: int, limit: int = 5):
    # 先从缓存中获取数据
    cached_related = await get_cache_related_news(news_id, category_id)
    if cached_related:
        return cached_related

    # 相关新闻推荐
    stmt = select(News).where(News.category_id == category_id,
                              News.id != news_id
                              ).order_by(News.views.desc(), News.publish_time.desc()
                                         ).limit(limit)
    result = await db.execute(stmt)
    # return result.scalars().all()
    related_news = result.scalars().all()
    # 列表推导式，推导出新闻的核心数据，然后再return

    # 转换为字典格式用于缓存和返回
    if related_news:
        related_data = [RelatedNewsResponse.model_validate(news).model_dump(mode="json",alias=False)
                            for news in related_news]
        await get_related_news(news_id, category_id, related_data)
        return related_news
    return []
    # return [{
    #     "id": news_detail.id,
    #     "title": news_detail.title,
    #     "content": news_detail.content,
    #     "image": news_detail.image,
    #     "author": news_detail.author,
    #     "publishTime": news_detail.publish_time,
    #     "categoryId": news_detail.category_id,
    #     "views": news_detail.views
    # } for news_detail in related_news]
