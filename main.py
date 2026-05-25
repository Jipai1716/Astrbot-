"""
astrbot_plugin_silent_filter
极简的沉默标记过滤插件

功能：
当 LLM 回复中包含 <STAY_SILENT> 标记时，清空消息链，阻止该消息发送到聊天平台。
配合角色卡中的"沉默输出规则"使用，让 bot 在判断不该发言时主动保持沉默。

适用场景：
- 多 bot 群聊环境，需要让 bot 自主判断是否发言
- 配合 AngelHeart、SpectreCore 等群聊插件使用

设计要点：
- 优先级设为 -100，让本插件先于其他装饰类钩子（如 AngelHeart 的 strip_markdown）执行
- 这样下游插件看到空消息链时会自动跳过处理，避免 <STAY_SILENT> 被记入对话历史污染上下文
"""

import re

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.message_components import Plain
from astrbot.api.star import Context, Star, register


# 沉默标记的正则。允许大小写不敏感，并兼容前后空白
SILENT_PATTERN = re.compile(r"<\s*STAY[_\s-]?SILENT\s*>", re.IGNORECASE)


@register(
    "astrbot_plugin_silent_filter",
    "Jipai",
    "检测 LLM 回复中的 <STAY_SILENT> 标记并阻止消息发送",
    "1.0.0",
)
class SilentFilterPlugin(Star):
    """沉默标记过滤插件"""

    def __init__(self, context: Context):
        super().__init__(context)
        logger.info("🤫 SilentFilter 沉默标记过滤插件已加载")

    @filter.on_decorating_result(priority=-100)
    async def filter_silent_marker(self, event: AstrMessageEvent):
        """
        检测消息链中是否包含 <STAY_SILENT> 标记
        命中则清空结果，阻止消息发送

        priority 设为 -100 意在让本插件先于其他装饰钩子执行：
        - AngelHeart 的 strip_markdown 钩子优先级是 200
        - 数值越小越先执行
        - 这样 AngelHeart 看到的就已经是空链，不会把 <STAY_SILENT> 记入对话总账
        """
        try:
            result = event.get_result()
            if result is None or not result.chain:
                return

            # 拼接消息链中所有文本内容
            full_text = ""
            for component in result.chain:
                if isinstance(component, Plain):
                    if component.text:
                        full_text += component.text
                elif hasattr(component, "text"):
                    text_attr = getattr(component, "text", None)
                    if text_attr:
                        full_text += text_attr

            # 检测是否包含沉默标记
            if SILENT_PATTERN.search(full_text):
                chat_id = event.unified_msg_origin
                logger.info(
                    f"🤫 SilentFilter[{chat_id}]: 检测到 <STAY_SILENT> 标记，已阻止消息发送"
                )
                # 清空消息链，让后续阶段跳过发送
                event.clear_result()
        except Exception as e:
            logger.error(
                f"SilentFilter: 处理 on_decorating_result 时发生异常: {e}",
                exc_info=True,
            )
            # 异常时不阻止消息发送，保守处理

    async def terminate(self):
        """插件被卸载/停用时调用"""
        logger.info("🤫 SilentFilter 沉默标记过滤插件已卸载")
