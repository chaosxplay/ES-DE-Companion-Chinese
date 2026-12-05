# 源码本地化审计

## 审计目标

对上游 ES-DE Companion 的 Kotlin 源码进行可重复扫描，优先发现 Compose UI 中直接写死的英文文字。审计报告是人工复核清单，不会自动把所有匹配项都翻译。

## 扫描范围

GitHub Actions 每次手动触发，或审计脚本/工作流变更时，会临时检出上游仓库 RobZombie9043/es-de-companion 的 master 分支，并扫描：

- Text("...") 形式的直接文本
- contentDescription 图标无障碍描述
- placeholder、label、title 和 supportingText 中直接传入的文本

报告以 TSV 格式作为 Actions artifact 提供。

## 人工筛选规则

以下内容不应机械翻译：

- 游戏标题、游戏描述、厂商、发行商等 ES-DE 游戏资料
- ROM 文件名、目录名、文件路径和用户自定义内容
- 包名、权限名、系统 API、协议字段和配置键
- 日志、调试信息及开发者诊断文字

需要翻译的用户界面文字应迁移到 Android string resources，界面通过 stringResource(...) 获取。复数、格式化参数和带占位符的提示应使用对应的 Android 资源类型，避免拼接导致语序错误。

## 后续实施顺序

1. 先处理应用名称、首次启动引导和主界面导航。
2. 再处理设置分类、设置项、权限提示和备份/恢复。
3. 然后处理游戏资料、媒体、应用抽屉、Dock 和组件编辑器。
4. 最后处理游戏指南、RetroAchievements、Thor 专属功能、更新提示和错误状态。
5. 建立资源完整性检查，确认英文 fallback、简体中文 values-zh-rCN 和繁体中文 values-zh-rTW 的资源键一致。

## 限制

当前脚本使用正则表达式，不是 Kotlin 编译器或完整语法解析器。多行表达式、字符串模板、变量常量、状态模型中的文案以及动态生成的文字可能漏检；匹配结果也可能包含非 UI 内容。因此每个模块仍需结合源码逐项复核。
