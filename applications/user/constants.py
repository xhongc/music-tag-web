# -*- coding: utf-8 -*-
"""用户模块常量。"""

# 出厂默认管理员账号与口令。
# 保留 admin/admin 以降低老用户的理解成本；登录后前端会弹窗提示修改，
# /user/info/ 返回 is_default_password 供前端判断。
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin"
