# -*- coding: utf-8 -*-
from __future__ import absolute_import, print_function, unicode_literals

import copy
import logging
import re

logger = logging

# 只接受 ${变量名}：变量名限 [A-Za-z_][A-Za-z0-9_]*
#
# 历史实现使用 Mako 的 Template(...).render_unicode(**data) 渲染标签字符串，
# 属于无沙箱模板注入（SSTI），任何 ${__import__('os').popen(...)} 都会在服务端
# 执行。现在改为纯变量查表替换：
#   * 只有 value_maps 中已存在的变量名会被替换；
#   * 任何表达式（括号、引号、点、空格、$ { } # 等）都不匹配，原样保留、绝不求值；
#   * 未知变量名同样原样保留，避免静默丢数据。
# 前端可用的占位符见 web/src/utils/musicVariables.js（与 MusicIDS.var_dict() 一一对应）。
TEMPLATE_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def format_constant_key(key):
    """
    @summary: format key to ${key}
    @param key:
    @return:
    """
    return "${%s}" % key


def deformat_constant_key(key):
    """
    @summary: deformat ${key} to key
    @param key:
    @return:
    """
    return key[2:-1]


class ConstantTemplate(object):
    def __init__(self, data):
        self.data = data

    def get_templates(self):
        templates = []
        data = self.data
        if isinstance(data, str):
            templates += self.get_string_templates(data)
        if isinstance(data, (list, tuple)):
            for item in data:
                templates += ConstantTemplate(item).get_templates()
        if isinstance(data, dict):
            for value in list(data.values()):
                templates += ConstantTemplate(value).get_templates()
        return list(set(templates))

    def resolve_data(self, value_maps):
        data = self.data

        if isinstance(data, str):
            return self.resolve_string(data, value_maps)
        if isinstance(data, list):
            ldata = [""] * len(data)
            for index, item in enumerate(data):
                ldata[index] = ConstantTemplate(copy.deepcopy(item)).resolve_data(
                    value_maps
                )
            return ldata
        if isinstance(data, tuple):
            ldata = [""] * len(data)
            for index, item in enumerate(data):
                ldata[index] = ConstantTemplate(copy.deepcopy(item)).resolve_data(
                    value_maps
                )
            return tuple(ldata)
        if isinstance(data, dict):
            for key, value in list(data.items()):
                data[key] = ConstantTemplate(copy.deepcopy(value)).resolve_data(
                    value_maps
                )
            return data
        return data

    @staticmethod
    def get_string_templates(string):
        """返回字符串中所有占位符字面量，如 ['${title}', '${artist}']"""
        return [match.group(0) for match in TEMPLATE_PATTERN.finditer(string)]

    @staticmethod
    def resolve_string(string, value_maps):
        if not isinstance(string, str):
            return string
        # 用解析出条件表达式中的key，返回的list ['${key1}','${key2}']
        templates = ConstantTemplate.get_string_templates(string)

        # 整个字符串就是一个占位符：直接返回变量值，保留原始类型
        if (
            len(templates) == 1
            and templates[0] == string
            and deformat_constant_key(string) in value_maps
        ):
            return value_maps[deformat_constant_key(string)]

        for tpl in templates:
            resolved = ConstantTemplate.resolve_template(tpl, value_maps)
            string = string.replace(tpl, resolved)
        return string

    @staticmethod
    def resolve_template(template, value_maps):
        """把单个 ${name} 占位符替换为 value_maps 中的值。

        不再使用任何模板引擎：只做白名单查表，未命中时原样返回。
        """
        if not isinstance(template, str):
            raise Exception(
                "constant resolve error, template[%s] is not a string" % template
            )
        match = TEMPLATE_PATTERN.fullmatch(template)
        if not match:
            return template
        name = match.group(1)
        if name not in value_maps:
            return template
        value = value_maps[name]
        return "" if value is None else str(value)
