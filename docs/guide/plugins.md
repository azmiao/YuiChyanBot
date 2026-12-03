# 插件安装

主项目自带的功能放在 `yuiChyan/core/`，第三方插件放在 `yuiChyan/plugins/`，两者分开管理。

本文只介绍主项目提供的安装方式。第三方插件的功能、依赖和配置，请看各插件自己的说明。

## 哪里找插件

可以查看 [第三方插件列表](https://github.com/stars/azmiao/lists/yuichyanbot-plugins)。列表不代表兼容性保证，安装前请确认插件支持当前项目版本，并只运行可信来源的代码。

## 安装步骤

1. 放入插件目录，保留插件原有结构。Windows 和 Linux 放到 `yuiChyan/plugins/`；Docker Compose 放到 `data/plugins/`。
2. 按插件说明配置并安装额外依赖。只在自己的 Bot 环境或派生镜像中安装，不要改系统 Python。
3. 在 `extra_plugins.json5` 中添加插件文件夹名和显示名称。文件位于 `yuiChyan/config/`；按安装指南部署 Docker 时，宿主机上是 `data/config/extra_plugins.json5`。
4. 重启机器人，查看日志并实际触发插件命令。目录缺失或整个插件导入失败时，Bot 会记错并继续加载其他插件；旧插件如果只有部分模块导入失败，仍会保留导入成功的模块。

例如，假设插件文件夹叫 `my_plugin`，放好后应是：

```text
yuiChyan/plugins/my_plugin/__init__.py
```

对应配置写成：

```json5
{
    "my_plugin": "我的插件",
}
```

这是安装格式示例，不是项目附带的插件。已有其他条目时，在原文件中添加，不要覆盖整份配置，也不要漏掉条目之间的英文逗号。

## Linux 安装包

先用 `./启动YuiChyan.sh` 完成首次初始化，再停止 Bot。把额外 Python 依赖按插件说明记录在包根目录的 `plugin-requirements.txt`；没有额外依赖时可跳过安装。在包根目录执行：

```bash
.venv-portable/bin/python -m pip install \
  -c requirements-portable.txt -r plugin-requirements.txt
```

`requirements-portable.txt` 约束 Bot 自带依赖的版本；如果解析冲突，选与当前 Bot 版本兼容的插件版本。系统库则按插件说明通过 Linux 包管理器安装。更新安装包后保留插件目录和依赖清单，在新虚拟环境中重新安装，不要复制旧 `.venv-portable`。

## Docker

Compose 已把宿主机的 `./data/plugins` 挂载到容器内的 `/app/yuiChyan/plugins`。例如，插件入口放在 `data/plugins/my_plugin/__init__.py`，在 `data/config/extra_plugins.json5` 注册后运行 `docker compose restart yuichyanbot`。

插件如果会将配置或数据写回自身目录，这个挂载也会保留这些文件；写到其他路径的文件按插件说明另行持久化。

需要额外依赖时，在 `plugin-requirements.txt` 中列出插件需要的包。在该文件旁创建 `Dockerfile.plugins`，基于官方镜像构建，不要进运行中的容器装包：

```dockerfile
ARG BOT_IMAGE
FROM ${BOT_IMAGE}

COPY plugin-requirements.txt /tmp/plugin-requirements.txt
RUN --mount=type=bind,from=ghcr.io/astral-sh/uv:0.11.19,source=/uv,target=/usr/local/bin/uv \
    uv export --locked --no-dev --no-emit-project --no-hashes -o /tmp/bot-constraints.txt \
    && uv pip install --no-cache --python /app/.venv/bin/python \
        -c /tmp/bot-constraints.txt -r /tmp/plugin-requirements.txt \
    && rm -f /tmp/bot-constraints.txt
```

```bash
docker build -f Dockerfile.plugins \
  --build-arg BOT_IMAGE=ghcr.io/azmiao/yuichyanbot:vX.Y.Z \
  -t yuichyanbot-with-plugins .
```

把 `vX.Y.Z` 换成目标版本；用 Actions 镜像时填 `docker load` 显示的镜像名和标签。然后在 `.env` 中设置 `YUICHYAN_IMAGE=yuichyanbot-with-plugins`，执行 `docker compose up -d --no-build`。升级官方镜像时重新构建派生镜像；无需变更挂载。

- 插件只需 `cv2` 且不依赖 OpenCV GUI 时，可选 `opencv-python-headless`；不要同时安装两个提供 `cv2` 的 OpenCV 包。
- 官方镜像仅安装无头 Chromium 所需系统库，不带 Xvfb。插件需要完整 Chromium 或 Xvfb 时，在派生镜像构建过程中运行 `/app/.venv/bin/python -m playwright install --with-deps chromium`。
- 插件向另一个容器中的 OneBot 发送本地文件时，让两边挂载到相同路径，或按插件说明改用 Base64。
- 依赖 Windows 专用模块或二进制的插件，不能单靠安装 Python 依赖在 Linux/Docker 上运行。

## 停用或卸载

如果只想在某个群关闭一个功能，由有相应权限的账号在群里发送 `@BOT禁用服务 服务名`。服务名可以先用 `@BOT服务列表` 查询，它不一定与插件文件夹名相同。

如果不再加载整个插件，从 `extra_plugins.json5` 中删除对应条目，然后重启机器人。确认不再需要后，可以删除插件文件夹；插件留下的数据要按它自己的说明处理。

## 帮助菜单

已登记插件的根目录有 `HELP.md` 时，主项目会把它加入帮助网页。插件还可以设置帮助命令，把帮助内容作为图片发送。

自己编写插件可参考 [插件开发](../develop/plugin-development.md)，帮助格式见 [HELP.md 编写规范](../develop/plugin-development.md#helpmd-编写规范)。
