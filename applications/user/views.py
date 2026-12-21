import hashlib

from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework.decorators import action
from rest_framework.response import Response

from applications.user.constants import (
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
)
from component.drf.viewsets import GenericViewSet


def is_default_admin_password(user):
    """是否仍在使用出厂默认口令 admin/admin。

    check_password 是 PBKDF2（约 300ms/次），用「密码哈希指纹」做缓存键：
    密码一改，键就变，天然失效，无需手动清理。
    """
    if not user or not user.is_authenticated:
        return False
    if user.username != DEFAULT_ADMIN_USERNAME:
        return False
    cache_key = "user:default_pwd:%s:%s" % (
        user.pk,
        hashlib.md5((user.password or "").encode()).hexdigest(),
    )
    try:
        cached = cache.get(cache_key)
        if cached is not None:
            return bool(cached)
    except Exception:
        pass
    result = user.check_password(DEFAULT_ADMIN_PASSWORD)
    try:
        cache.set(cache_key, result, 3600)
    except Exception:
        pass
    return result


class UserViewSets(GenericViewSet):
    @action(methods=['GET'], detail=False)
    def info(self, request, *args, **kwargs):
        return Response({
            "username": request.user.username,
            "role": "admin" if request.user.is_superuser else "other",
            # 仍在使用出厂默认口令时前端弹窗提示修改
            "is_default_password": is_default_admin_password(request.user),
        })

    @action(methods=['POST'], detail=False)
    def change_password(self, request, *args, **kwargs):
        """当前登录用户修改自己的密码。"""
        old_password = request.data.get("old_password") or ""
        new_password = request.data.get("new_password") or ""
        user = request.user
        if not user.check_password(old_password):
            return Response({"result": False, "message": "原密码错误"}, status=400)
        if len(new_password) < 6:
            return Response({"result": False, "message": "新密码至少 6 位"}, status=400)
        if new_password == DEFAULT_ADMIN_PASSWORD:
            return Response({"result": False, "message": "不能继续使用默认密码"}, status=400)
        if new_password == old_password:
            return Response({"result": False, "message": "新密码不能与原密码相同"}, status=400)
        user.set_password(new_password)
        user.save(update_fields=["password"])
        return Response({
            "result": True,
            "message": "success",
            "data": {"is_default_password": is_default_admin_password(user)},
        })
