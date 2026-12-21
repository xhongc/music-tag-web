# -*- coding: utf-8 -*-
"""路径越权防护。

背景：``/apimt/file_list``、``/apimt/tidy_folder``、``/apimt/update_id3``
等接口原先把前端传入的绝对路径直接交给 ``os.scandir`` / ``shutil.move`` /
``music_tag.load_file``，等于把整个容器文件系统开放给任意登录用户
（可列 ``/etc``、可移动/覆盖媒体库之外的任意文件）。

这里统一在"接口入参校验"处把路径收敛到允许的根目录内：

* 允许的根目录：媒体库、WebDAV 挂载、下载目录、虚拟文件系统目录；
* 允许单独列出 ``BASE_DIR``（应用根）本身，因为前端文件树的上一级会走到
  ``/app``，而 ``ListFile`` 已在该层只放行 media/webdav/download/virtual；
* 一律先 ``realpath``，因此 ``..`` 与指向外部的软链接都无法绕过。

注意：只校验"确实是路径"的字段。``select_data`` / ``dir_list`` 里的 ``name``
是文件名而非路径，不能当路径校验（它们通过 ``os.path.basename`` 在
``select_data_iter`` 里单独收敛）。
"""

import os

from django.conf import settings
from rest_framework.exceptions import ValidationError

# 值为路径字符串的请求字段
PATH_FIELDS = ("file_path", "file_full_path", "root_path", "source_path", "target_path")

_ALLOWED_ROOT_SETTING_NAMES = (
    "MEDIA_ROOT",
    "MUSIC_FOLDER_PREFIX",
    "WEBDAV_FOLDER_PREFIX",
    "DOWNLOAD_PATH",
    "DOWNLOAD_PATH_CUSTOM",
    "WATCH_FILE_PATH",
    "VIRTUAL_ROOT_PREFIX",
)


def allowed_roots():
    """返回允许访问的根目录（realpath 后的绝对路径列表）。"""
    roots = []
    for name in _ALLOWED_ROOT_SETTING_NAMES:
        value = getattr(settings, name, None)
        if not value:
            continue
        root = os.path.realpath(str(value))
        if root not in roots:
            roots.append(root)
    return roots


def _base_dir():
    return os.path.realpath(str(getattr(settings, "BASE_DIR", os.getcwd())))


def normalize(path):
    """把用户传入路径规范化为绝对 realpath；非法输入抛 ValidationError。"""
    if not isinstance(path, str):
        raise ValidationError("路径参数格式错误")
    raw = path.strip()
    if not raw or "\x00" in raw:
        raise ValidationError("路径参数格式错误")
    if not os.path.isabs(raw):
        raw = os.path.join(str(settings.BASE_DIR), raw)
    return os.path.realpath(raw)


def is_allowed(path, allow_base_dir=False):
    """判断路径是否落在允许的根目录内。

    allow_base_dir: 是否允许 BASE_DIR 本身（仅 file_list 用于文件树根节点，
    且视图层会把它映射为媒体库根目录，因此不会真正列出源码目录）。
    """
    target = normalize(path)
    if allow_base_dir and target == _base_dir():
        return True
    for root in allowed_roots():
        try:
            if os.path.commonpath([root, target]) == root:
                return True
        except ValueError:
            # 跨盘符等异常情况
            continue
    return False


def assert_safe_path(path, allow_base_dir=False):
    """校验单个路径，越权时抛 DRF ValidationError（HTTP 400）。"""
    if path in (None, ""):
        return path
    if not is_allowed(path, allow_base_dir=allow_base_dir):
        raise ValidationError({"detail": "路径越权：仅允许访问媒体库目录"})
    return path


def _looks_like_path(value):
    return isinstance(value, str) and value.startswith((os.sep, "/", "./", "../"))


def assert_safe_name(name):
    """校验文件名只允许是 basename，禁止 "../" 之类的目录穿越。"""
    if name in (None, ""):
        return name
    if not isinstance(name, str):
        raise ValidationError("文件名参数格式错误")
    if "/" in name or "\\" in name or name in (".", "..") or "\x00" in name:
        raise ValidationError({"detail": "文件名非法：不允许包含路径分隔符"})
    return name


def validate_payload_paths(validated_data, allow_base_dir=False):
    """对已通过序列化校验的请求数据做路径越权检查。"""
    if not isinstance(validated_data, dict):
        return validated_data

    for field in PATH_FIELDS:
        value = validated_data.get(field)
        if isinstance(value, str) and value:
            assert_safe_path(value, allow_base_dir=allow_base_dir)

    # music_id3 / rename 类接口的文件名必须是 basename
    for field in ("file_name", "filename"):
        value = validated_data.get(field)
        if isinstance(value, str) and value:
            assert_safe_name(value)

    # music_id3_info: [{"file_full_path": "...", "filename": "...", ...}, ...]
    for field in ("music_id3_info", "music_info_list"):
        items = validated_data.get(field)
        if not isinstance(items, (list, tuple)):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            for key in ("file_full_path", "file_path"):
                value = item.get(key)
                if isinstance(value, str) and value:
                    assert_safe_path(value)
            value = item.get("filename")
            if isinstance(value, str) and value:
                assert_safe_name(value)

    # paths: 可能是 ["/a/b", ...]，也可能是 [{"file_path": ...}, ...]
    paths = validated_data.get("paths")
    if isinstance(paths, (list, tuple)):
        for item in paths:
            if _looks_like_path(item):
                assert_safe_path(item)
            elif isinstance(item, dict):
                for key in ("file_path", "file_full_path"):
                    value = item.get(key)
                    if isinstance(value, str) and value:
                        assert_safe_path(value)

    return validated_data
