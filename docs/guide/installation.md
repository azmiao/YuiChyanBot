# 安装说明

选择 Windows 绿色包、Linux 包、Docker 或源码安装。装好后，都需要修改配置并连接 QQ。

## 方式一：Windows 绿色包

1. 到 [GitHub Releases](https://github.com/azmiao/YuiChyanBot/releases) 按设备架构下载 `YuiChyanBot-Portable-vX.Y.Z.zip`（Windows x64）或 `YuiChyanBot-Portable-Arm64-vX.Y.Z.zip`（Windows ARM64，使用 Windows x64 兼容层）。需要未发布版本时，可在 [GitHub Actions](https://github.com/azmiao/YuiChyanBot/actions/workflows/build.yml) 下载对应产物（需要登录 GitHub）。
2. 解压绿色包后，双击 `启动YuiChyan.bat`。
3. 等待首次初始化完成，再关闭机器人，按下面的说明修改配置。

普通版绿色包自带 Python 和 Python 依赖，首次启动仍需联网下载 Chromium 浏览器，用于生成聊天帮助图片。无浏览器版下载 `YuiChyanBot-Portable-NoBrowser`，双击其中的 `启动YuiChyan-无浏览器.bat`；它不会下载或启动浏览器，聊天帮助直接返回文字和网页帮助链接，网页帮助仍可访问。

## 方式二：Linux 包

1. 按设备架构下载 `YuiChyanBot-Linux-vX.Y.Z.tar.gz`（Linux x64）或 `YuiChyanBot-Linux-Arm64-vX.Y.Z.tar.gz`（Linux ARM64）并解压。包以 Ubuntu 24.04 为构建环境；需要对应架构的 CPython 3.13 和 `venv`。如果解释器不叫 `python3.13`，可以用 `PYTHON=/路径/python` 指定。
2. 在解压后的目录运行 `./启动YuiChyan.sh`。Python 依赖从包内安装，首次初始化需联网下载 Chromium。
3. 无浏览器版文件名增加 `-NoBrowser`，分别运行 `./启动YuiChyan-无浏览器.sh`，不需要 Chromium。

需要额外功能时，参见 [Linux 插件安装](plugins.md#linux-安装包)。

## 方式三：Docker Compose

安装 Docker 和 Compose v2 后，在项目目录执行。默认从源码构建，不需要已有 GHCR 镜像：

```bash
docker compose up -d --build
```

首次启动生成 `data/config/` 下的配置后，用 `docker compose stop` 停止容器，修改配置，再用 `docker compose up -d` 启动。运行日志可用 `docker compose logs -f yuichyanbot` 查看。

Compose 会把配置、数据和插件分别保存在 `data/config/`、`data/res/` 和 `data/plugins/`；已有 `docker run` 部署可先停止旧容器，把 Compose 放在同一部署目录下沿用这些目录。插件安装见 [Docker 插件安装](plugins.md#docker)。

Bot 在容器内监听 `0.0.0.0:2333`，宿主机默认只开放 `127.0.0.1:2333`。如端口冲突，在 `compose.yaml` 同目录的 `.env` 中设置 `YUICHYAN_HOST_PORT=其他端口`；确需从别的机器访问时，可设置 `YUICHYAN_BIND_IP` 为指定的宿主机地址，先配置管理员密码、连接密钥和防火墙。容器内端口仍保持 `2333`。

### 使用预构建镜像

先用 `docker pull` 拉取已发布的 `ghcr.io/azmiao/yuichyanbot:vX.Y.Z`，或用 `docker load -i YuiChyanBot-Image.tar.gz` 导入 Actions 镜像。把实际镜像名和标签写入同目录 `.env` 的 `YUICHYAN_IMAGE`，再执行：

```bash
docker compose up -d --no-build
```

镜像不在本机时，Compose 不会替你拉取。官方镜像提供 Linux x64 与 ARM64 架构；普通版自带生成帮助图片所需的无头 Chromium，无浏览器版使用 `-no-browser` 后缀且不包含 Chromium。ARM64 镜像标签使用 `-arm64`，无浏览器 ARM64 使用 `-arm64-no-browser`。

### 与其他容器共用 `normal-net`

默认无需额外创建网络。如果 NapCat 等 OneBot 实现已经在外部 `normal-net` 上，可以在同目录创建 `compose.override.yaml`：

```yaml
networks:
  default:
    external: true
    name: normal-net
```

`normal-net` 必须已存在；让 OneBot 连接 `ws://yuichyanbot:2333/ws/`，不要填容器自己的 `127.0.0.1`。共享网络上的其他容器也能访问 Bot，请先修改默认密码并设置连接密钥。如果 OneBot 不能读取 Bot 容器的图片路径，可在 `xqa_config.json5` 中将 `IS_BASE64` 设置为 `true` 后再录入图片回答。

## 方式四：源码安装

### 1. 安装 uv 和 Git

[uv](https://docs.astral.sh/uv/getting-started/installation/) 用来准备 Python 环境和安装依赖。在 PowerShell 中运行：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

安装后重新打开 PowerShell，运行 `uv --version`，能看到版本号即可。

下载代码还需要 [Git](https://git-scm.com/downloads/win)。下面的命令都在项目文件夹中运行。

### 2. 下载代码和依赖

```powershell
git clone https://github.com/azmiao/YuiChyanBot.git
cd YuiChyanBot
uv sync
uv run playwright install chromium
```

`uv sync` 会准备 Python 环境并安装依赖，最后一条命令安装生成帮助图片用的浏览器。Linux 上可用 `uv run playwright install --with-deps chromium` 一并安装浏览器的系统依赖。

也可以在下载代码后双击 `更新依赖.bat`。脚本会询问下载浏览器时是否使用代理，没有代理就选 `N`。

### 3. 首次启动

双击 `启动YuiChyan.bat`，或运行：

```powershell
uv run runYuiChyan.py
```

首次启动会生成配置文件。先关闭机器人，再继续下面的设置。

## 修改配置

打开 `yuiChyan/config/base_config.json5`（Docker 安装为 `data/config/base_config.json5`），至少检查这些设置：

- `SUPERUSERS`：改成你自己的 QQ 号，这是管理机器人的账号，不是机器人账号。
- `MANAGER_PASSWORD`：改成自己的后台密码，不要保留默认值。
- `HOST`：直接在宿主机运行且只需本机访问时，建议设为 `"127.0.0.1"`；Docker 内保持 `"0.0.0.0"`。
- `PORT`：默认 `2333`，连接工具中的端口要与它一致。
- `ACCESS_TOKEN`：设置连接验证用的密钥，并在连接工具中填写相同的值，不要公开。

默认开启群授权。连接成功后，可以用管理员账号私聊机器人，发送 `变更授权 群号+30`，给指定群增加 30 天授权。更多设置见 [配置说明](configuration.md)。

## 连接 QQ

本项目不会直接登录 QQ，需要配合连接工具使用：

- [LLOneBot](https://github.com/LLOneBot/LLOneBot)
- [NapCat](https://github.com/NapNeko/NapCatQQ)

按照所选工具的官方说明安装并登录机器人账号，再在其设置中添加 **OneBot V11 反向 WebSocket** 连接。同一台电脑上的默认地址为：

```text
ws://127.0.0.1:2333/ws/
```

端口要与 `PORT` 一致（Compose 宿主机访问使用 `YUICHYAN_HOST_PORT`；同一 Docker 网络内使用 `2333`）。如果设置了 `ACCESS_TOKEN`，两边也要一致。上面的 `127.0.0.1` 地址只适用于进程直接访问本机；OneBot 在容器中时，按 [共用网络](#与其他容器共用-normal-net) 配置，不要为了连接方便直接把后台暴露到公网。

## 确认可以使用

1. 启动 QQ 连接工具，确认账号已登录。
2. 启动 YuiChyanBot，检查连接工具是否显示已连上 WebSocket。
3. 保持默认群授权开关时，在机器人所在群发送 `查询授权`。未授权的群也能查询；收到回复即可确认消息能正常往返。
4. 启动后，在同一台电脑打开 `http://127.0.0.1:2333/help`，可以查看帮助网页。修改过端口时，地址也要跟着改。

日志里的“YuiChyanBot实例 启动成功”只表示程序创建了机器人实例，不代表已经连上 QQ。

没有回复时，先检查两边的连接地址和密钥，再检查群授权、功能是否启用，以及命令是否需要 @机器人。

## 本地测试（可选）

源码中提供了 FakeBot，可以在终端里模拟消息，不用登录 QQ。它不会代替机器人主程序，需要先启动 YuiChyanBot，再打开另一个终端运行：

```powershell
uv run runFakeBot.py
```

也可以双击 `启动FakeBot.bat`。测试前检查 `runFakeBot.py` 顶部的连接地址、连接密钥和测试账号设置，确保与机器人配置一致。

- 直接输入文字：模拟群消息。
- 以 `/` 开头：模拟私聊。
- 以 `~` 开头：模拟戳一戳。

测试群同样受群授权和功能开关影响。FakeBot 只适合简单调试，不能代替真实 QQ 环境的测试。
