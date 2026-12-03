# 项目介绍

YuiChyanBot（优衣酱）是一个 QQ 机器人框架，最初是自用项目，部分设计参考了 [HoshinoBot](https://github.com/Ice9Coffee/HoshinoBot)。

## 能做什么

- 设置你问我答，让机器人按设定的内容回复。
- 使用翻译、文字识别、掷骰子、群抽奖等自带功能。
- 为不同群开启或关闭功能，也可以在网页上管理。
- 管理哪些群可以使用机器人，并在授权快到期时提醒。
- 查看帮助网页；功能也可以提供图片形式的帮助。

具体命令见 [自带功能](features.md)。第三方插件需要另行安装，不包含在上述自带功能中。

## 使用前准备

- 一台能运行 Windows 绿色包、Linux 包或 Docker 镜像的电脑。Windows 绿色包面向 64 位 Windows，建议使用 Windows 10 或更新版本。
- 一个用于机器人的 QQ 账号。
- LLOneBot 或 NapCat：负责连接 QQ，再把消息交给本项目。请按它们各自的文档安装，并遵守相关平台的使用规则。
- Windows 绿色包和 Docker 镜像自带 Python；Linux 包需要 CPython 3.13。从源码安装时需要 uv，Python 版本要求为 3.13 及以上。

一个程序只连接一个机器人账号。不同连接工具的接口可能有差异，部分功能也依赖外部网站，不能保证一直可用。项目以自用为主，更新和修复时间不固定。

准备好后，可以按 [安装说明](installation.md) 操作。

## 开发时用到的工具

普通使用可以跳过这一节。

| 工具 | 用途 |
|:-----|:-----|
| NoneBot 1.x、aiocqhttp | 接收和发送机器人消息 |
| OneBot V11 | 与 LLOneBot、NapCat 等工具交换消息 |
| uv | 管理 Python 和项目依赖 |
| rocksdict（RocksDB） | 保存问答、授权等数据 |
| Playwright（Chromium） | 把帮助内容生成图片 |
| Quart、Jinja2 | 提供帮助和管理网页 |
