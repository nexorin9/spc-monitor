"""国际化模块 - 支持中英文界面"""
from .zh_CN import MESSAGES as ZH_MESSAGES
from .en_US import MESSAGES as EN_MESSAGES

AVAILABLE_LANGUAGES = {
    "zh_CN": ZH_MESSAGES,
    "en_US": EN_MESSAGES,
    "zh": ZH_MESSAGES,
    "en": EN_MESSAGES,
}

DEFAULT_LANGUAGE = "zh_CN"


def get_messages(lang: str) -> dict:
    """获取指定语言的翻译消息"""
    return AVAILABLE_LANGUAGES.get(lang, AVAILABLE_LANGUAGES.get(DEFAULT_LANGUAGE))


def t(lang: str, key: str, **kwargs) -> str:
    """翻译函数

    Args:
        lang: 语言代码 (zh_CN, en_US, zh, en)
        key: 翻译键名
        **kwargs: 格式化参数

    Returns:
        翻译后的字符串
    """
    messages = get_messages(lang)
    message = messages.get(key, key)
    if kwargs:
        try:
            return message.format(**kwargs)
        except (KeyError, ValueError):
            return message
    return message
