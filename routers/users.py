from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from models.users import User
from schemas.users import UserRequest, UserUpdateRequest, UserChangePasswordRequest
from crud import users
from utils.auth import get_current_user

router = APIRouter(prefix="/api/user", tags=["users"])


@router.post("/register")
async def api_get_register(user_data: UserRequest, db: AsyncSession = Depends(get_db)):
    # 注册逻辑：验证用户是否存在 -> 创建用户 -> 生成Token -> 响应结果
    existion_user = await users.get_user_by_username(db, user_data.username)
    if existion_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户已存在")
    user = await users.create_user(db, user_data)
    token = await users.create_token(db, user.id)
    return {
        "code": 200,
        "message": "注册成功",
        "data": {
            "token": token,
            "userInfo": {
                "id": user.id,
                "username": user.username,
                "bio": user.bio,
                "avatar": user.avatar
            }
        }
    }


@router.post("/login")
async def api_get_login(user_data: UserRequest, db: AsyncSession = Depends(get_db)):
    # 检查用户是否存在 -> 验证密码(明密文) -> 生成访问令牌(token)
    user = await users.authenticate_user(db, user_data.username, user_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户或密码错误")
    token = await users.create_token(db, user.id)

    return {
        "code": 200,
        "message": "登录成功",
        "data": {
            "token": token,
            "userInfo": {
                "id": user.id,
                "username": user.username,
                "nickname": user.nickname,
                "avatar": user.avatar,
                "bio": user.bio
            }
        }
    }


# 查看用户信息
@router.get("/info")
async def api_user_info(user: User = Depends(get_current_user)):  # 依赖注入
    # 查看Token -> 检查有效性 -> 查找对应用户

    return {
        "code": 200,
        "message": "获取用户信息成功",
        "data": {
            "id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "avatar": user.avatar,
            "gender": user.gender,
            "bio": user.bio
        }
    }


# 修改用户信息
@router.put("/update")
async def update_user_info(user_data: UserUpdateRequest, user: User = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    # 查看Token -> 检查有效性 -> 查找对应用户 -> 更新用户信息(用户输入，put提交 -> 请求体参数 -> 定义pydentic模型类)
    user = await users.update_user(db, user.username, user_data)
    return {
        "code": 200,
        "message": "更新用户信息成功",
        "data": {
            "id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "avatar": user.avatar,
            "gender": user.gender,
            "bio": user.bio
        }
    }


@router.put("/password")
async def update_password(password_data: UserChangePasswordRequest,
                          user: User = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    # 查看Token -> 检查有效性 -> 新密码转密文 -> 更新密码(用户输入，put提交 -> 请求体参数 -> 定义pydentic模型类)
    res_change_pwd = await users.change_password(db,user, password_data.old_password, password_data.new_password)
    if not res_change_pwd:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,detail="修改密码失败，请稍后重试")

    return {
        "code": 200,
        "message": "修改密码成功"
    }
