# SilentFilter 沉默标记过滤插件

一个极简的 AstrBot 插件，用于检测 LLM 回复中的 `<STAY_SILENT>` 标记并阻止该条消息发送到聊天平台。

## 适用场景

多 bot 群聊环境下，需要让 bot 根据角色卡中的逻辑自主判断"该不该说话"。当 bot 判断当前消息不需要由自己回应时，输出 `<STAY_SILENT>` 标记，本插件会拦截这条回复，避免向群里发送无意义内容。

典型搭配：

- AngelHeart 群聊插件
- 多账号共用一个 AstrBot 实例的场景
- 角色卡中包含"沉默输出规则"的人格设定

## 工作原理

监听 `on_decorating_result` 钩子（消息发送给平台前的最后阶段），检查消息链中是否包含 `<STAY_SILENT>` 标记，命中则调用 `event.clear_result()` 清空消息链，让下游 RespondStage 跳过发送。

匹配规则使用大小写不敏感的正则，兼容以下变体：

- `<STAY_SILENT>`
- `<stay_silent>`
- `<STAY SILENT>`
- `<STAY-SILENT>`
- `< STAY_SILENT >`

## 优先级设计

`priority=-100`，让本插件先于其他装饰类钩子执行。AngelHeart 的 `strip_markdown` 钩子优先级是 200（数值越大越后执行），因此 SilentFilter 会先清空消息链，AngelHeart 看到空链后会自动跳过序列化和入账，避免 `<STAY_SILENT>` 被记入对话总账污染上下文。

## 安装

将整个 `astrbot_plugin_silent_filter` 目录放到 AstrBot 的 `data/plugins/` 下，重启 AstrBot 或在 WebUI 中重载插件即可。

```
AstrBot/data/plugins/
└── astrbot_plugin_silent_filter/
    ├── main.py
    ├── metadata.yaml
    └── README.md
```

## 角色卡配合用法

在角色卡的发言决策协议中加入：

```markdown
### 沉默输出规则

当判断当前消息不需要自己回复时，只输出一个 `<STAY_SILENT>` 标记，
不要输出任何其他内容、不要解释原因、不要输出思考过程。
```

## 验证方法

让 bot 在某个不该回复的场景下输出 `<STAY_SILENT>`，观察 AstrBot 日志中是否出现：

```
🤫 SilentFilter[xxx]: 检测到 <STAY_SILENT> 标记，已阻止消息发送
```

同时确认群里没有收到这条消息即可。
