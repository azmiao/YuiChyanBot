import asyncio
import importlib
import os.path
from time import monotonic
from typing import List, LiteralString, Dict, Any, Optional

import nonebot
from aiocqhttp import Message, MessageSegment
from jinja2 import FileSystemLoader
from nonebot import NoneBot, load_plugin, load_plugins, CQHttpError

import yuiChyan.config
from yuiChyan.config import ENABLE_AUTH
from yuiChyan.exception import *
from yuiChyan.log import new_logger, AioCqhttpEventFilter
from yuiChyan.resources import *
from yuiChyan.trigger import trigger_chain


# 仅支持单个QQ号的YuiChyanBot
class YuiChyan(NoneBot):
    # 群列表缓存有效期（秒）
    GROUP_CACHE_TTL: float = 300.0

    def __init__(self, config_object=None):
        super().__init__(config_object)
        # 群列表缓存与状态 | 每个实例独立
        self._group_list_cache: Optional[list] = None
        self._group_list_cache_at: float = 0.0
        self._group_cache_lock = asyncio.Lock()
        # WebSocket 连接观测状态
        self._ws_connect_count: int = 0
        self._ws_disconnect_count: int = 0
        self._ws_connected_at: Optional[float] = None
        self._ws_last_disconnect_at: Optional[float] = None
        self._ws_last_disconnect_reason: Optional[str] = None
        logger.info('> YuiChyanBot实例 启动成功')

    # 协议端建立连接时记录状态
    def _record_ws_connected(self):
        self._ws_connect_count += 1
        self._ws_connected_at = monotonic()
        logger.info(f'> 协议端已连接，当前连接数 [{len(self._wsr_api_clients)}]')

    # 协议端断开连接时记录状态
    def _record_ws_disconnected(self, reason: Optional[str] = None):
        self._ws_disconnect_count += 1
        self._ws_last_disconnect_at = monotonic()
        self._ws_last_disconnect_reason = reason
        logger.warning(f'> 协议端已断开，当前连接数 [{len(self._wsr_api_clients)}]')

    # 覆盖 aiocqhttp 的连接登记，用于记录连接状态
    def _add_wsr_api_client(self) -> None:
        super()._add_wsr_api_client()
        self._record_ws_connected()

    def _remove_wsr_api_client(self) -> None:
        super()._remove_wsr_api_client()
        self._record_ws_disconnected()

    # 获取当前 WebSocket 连接状态 | 用于观测与排障
    def get_connection_status(self) -> Dict[str, Any]:
        self_ids = [int(self_id) for self_id in self._wsr_api_clients.keys() if str(self_id) != '*']
        return {
            'connected': bool(self_ids),
            'connection_count': len(self._wsr_api_clients),
            'self_id': self_ids[0] if self_ids else None,
            'connect_count': self._ws_connect_count,
            'disconnect_count': self._ws_disconnect_count,
            'connected_at': self._ws_connected_at,
            'last_disconnect_at': self._ws_last_disconnect_at,
            'last_disconnect_reason': self._ws_last_disconnect_reason,
        }

    # 获取bot的QQ
    def get_self_id(self) -> int:
        # 每次读取当前连接，避免协议端重连或换号后仍返回旧值
        qq_list = [int(self_id) for self_id in self._wsr_api_clients.keys() if str(self_id) != '*']
        if not qq_list:
            raise InterFunctionException('> 获取YuiChyan自身QQ号失败，可能是协议实现客户端未启动')
        return qq_list[0]

    # 请求群列表 | LuckyLilliaBot支持no_cache，确保绕过协议端群列表缓存
    async def _request_group_list(self, self_id: int) -> list:
        try:
            return await self.call_action(
                'get_group_list',
                self_id=self_id,
                no_cache=True
            )
        except CQHttpError as e:
            raise InterFunctionException(
                f'> 获取YuiChyan群列表失败，可能是协议实现客户端未启动：{e}')

    # 刷新群列表缓存 | expected_group_id不在结果中时不覆盖现有缓存
    async def _refresh_group_list(self, expected_group_id: Optional[int] = None) -> list:
        async with self._group_cache_lock:
            group_list = await self._request_group_list(self.get_self_id())
            if (
                    expected_group_id is None
                    or any(int(group['group_id']) == int(expected_group_id) for group in group_list)
            ):
                self._group_list_cache = group_list
                self._group_list_cache_at = monotonic()
            return group_list

    # 获取bot所加的群列表 | 带TTL缓存，失败不写入缓存，连接恢复后可自动重试
    async def get_cached_group_list(self, use_cache: bool = True) -> list:
        now = monotonic()
        cache_valid = (
            self._group_list_cache is not None
            and now - self._group_list_cache_at < self.GROUP_CACHE_TTL
        )
        if (not use_cache) or (not cache_valid):
            await self._refresh_group_list()
        return self._group_list_cache or []

    # 入群后等待协议端完成同步，再刷新群列表
    async def refresh_group_list_after_join(self, group_id: int) -> list:
        last_group_list = self._group_list_cache or []
        for delay in (0, 2, 5, 10):
            if delay:
                await asyncio.sleep(delay)
            try:
                group_list = await self._refresh_group_list(group_id)
            except InterFunctionException as e:
                logger.warning(str(e))
                continue
            last_group_list = group_list
            if any(int(group['group_id']) == int(group_id) for group in group_list):
                logger.info(f'> 入群群 [{group_id}] 已同步至群列表')
                return group_list
        logger.warning(f'> 入群群 [{group_id}] 暂未出现在群列表，保留原有群列表缓存')
        return last_group_list


# 全局唯一的BOT实例
yui_bot: Optional[YuiChyan] = None
# 全局默认的logger实例
logger = new_logger('YuiChyan', config.DEBUG)
# 插件帮助文档列表
help_list: List[Dict[str, LiteralString | str | bytes | int]] = []
# Quart资源路径
help_res_dir = os.path.abspath(os.path.join(code_dir, 'core', 'manager', 'help_res'))


# 获取当前BOT实例
def get_bot() -> YuiChyan:
    global yui_bot
    if yui_bot is None:
        raise YuiNotFoundException('YuiChyanBot实例还未启动!')
    return yui_bot


# 启动 YuiChyanBot 计时器
async def _start_scheduler():
    if nonebot.scheduler and not nonebot.scheduler.running:
        nonebot.scheduler.configure(config.APSCHEDULER_CONFIG)
        nonebot.scheduler.start()
        logger.info('> YuiChyanBot 核心计时器启动成功！')


# 关闭 YuiChyanBot 资源
async def _close_resources():
    await close_browser()
    close_all_db()
    logger.info('> YuiChyanBot 资源已释放')


# 启动 Playwright 浏览器
async def _start_browser():
    await start_browser()
    logger.info('> YuiChyanBot Playwright 浏览器启动成功！')


# 创建 YuiChyanBot 实例
def create_instance() -> YuiChyan:
    global yui_bot

    config_logger = new_logger('config', config.DEBUG)
    config_logger.info("=== 开始加载核心配置 ===")
    importlib.import_module('yuiChyan.config')
    # 使用基础配置启动
    yui_bot = YuiChyan(config)

    # 配置 Quart App
    # 注意：Quart 0.22+ 起 access log 改由 app.logger 输出，而 Quart('') 的 app.logger
    # 实际就是 root logger（默认 WARNING 级），会吞掉 WS 握手等 INFO 级别的访问日志，
    # 因此这里显式指定为项目自己的 logger
    server_logger = new_logger('YuiChyan.Server', config.DEBUG)
    # 屏蔽 aiocqhttp 自带的低信息量事件日志（received event: xxx）
    server_logger.addFilter(AioCqhttpEventFilter())
    yui_bot.server_app.logger = server_logger
    yui_bot.server_app.static_folder = os.path.join(help_res_dir, 'static')
    yui_bot.server_app.jinja_env.loader = FileSystemLoader(os.path.join(help_res_dir, 'template'))
    yui_bot.server_app.secret_key = os.urandom(24)
    # App 启动前载入计时器；无浏览器版不启动 Playwright。
    yui_bot.server_app.before_serving(_start_scheduler)
    if not config.NO_BROWSER:
        yui_bot.server_app.before_serving(_start_browser)
    else:
        config_logger.info('> YuiChyanBot 无浏览器版：跳过 Playwright 浏览器启动')
    # App 关闭时释放资源
    yui_bot.server_app.after_serving(_close_resources)

    # 加载插件
    _load_core_plugins(config_logger)
    _load_external_plugins(config_logger)
    config_logger.info("=== 所有插件加载完成 ===")

    # 装载消息处理触发器和处理器
    @_message_preprocessor
    async def _handle_message(bot: YuiChyan, event: CQEvent, _):
        await _process_message(bot, event)

    # DEBUG 模式下打印事件与消息的真实内容（仅在 DEBUG 级别下输出）
    @yui_bot.before('message', 'notice', 'request', 'meta_event')
    async def _log_event(event: CQEvent):
        parts = [f'事件 [{event.name}]']
        if event.get('group_id'):
            parts.append(f'群 [{event.group_id}]')
        if event.get('user_id'):
            parts.append(f'用户 [{event.user_id}]')
        if event.get('raw_message'):
            parts.append(f'消息 [{event.raw_message}]')
        logger.debug(' | '.join(parts))

    return yui_bot


# 加载核心插件
def _load_core_plugins(config_logger):
    config_logger.info("=== 开始加载核心插件 ===")
    for core_plugin in config.CORE_MODULE:
        load_plugins(str(os.path.join(code_dir, 'core', core_plugin)),
                     f'yuiChyan.core.{core_plugin}')
        help_path = os.path.join(code_dir, 'core', core_plugin, 'HELP.md')
        if os.path.exists(help_path):
            help_ = {
                'name': config.CORE_PLUGINS[core_plugin],
                'path': help_path,
            }
            help_list.append(help_)
        config_logger.info(f'> 核心插件 [{core_plugin}] 加载成功')


def _has_legacy_plugin_modules(plugin_dir: str) -> bool:
    with os.scandir(plugin_dir) as entries:
        return any(
            entry.name[0].isascii() and entry.name[0].isalnum() and (
                entry.is_file() and entry.name.endswith('.py')
                or entry.is_dir() and os.path.isfile(os.path.join(entry.path, '__init__.py'))
            )
            for entry in entries
        )


# 加载第三方插件
def _load_external_plugins(config_logger):
    config_logger.info("=== 开始加载拓展插件 ===")
    plugins_path = os.path.join(current_dir, 'plugins')
    if not os.path.exists(plugins_path):
        os.makedirs(plugins_path, exist_ok=True)
    for plugin_name in config.MODULES_ON:
        plugin_dir = os.path.join(plugins_path, plugin_name)
        module_path = f'yuiChyan.plugins.{plugin_name}'
        try:
            # 保留旧式子模块的加载顺序及 NoneBot 注册归属，不在旧式加载失败后重试包入口。
            if os.path.isfile(os.path.join(plugin_dir, '__init__.py')) and not _has_legacy_plugin_modules(plugin_dir):
                loaded_count = int(load_plugin(module_path) is not None)
            else:
                loaded_count = len(load_plugins(plugin_dir, module_path))
        except OSError as exc:
            config_logger.error(f'> 拓展插件 [{plugin_name}] 无法读取目录 {plugin_dir}：{exc}')
            continue
        if not loaded_count:
            config_logger.error(f'> 拓展插件 [{plugin_name}] 未加载任何模块，请检查入口文件和上方错误')
            continue

        help_path = os.path.join(plugin_dir, 'HELP.md')
        if os.path.exists(help_path):
            help_ = {
                'name': config.EXTRA_PLUGINS[plugin_name],
                'path': help_path,
            }
            help_list.append(help_)
        config_logger.info(f'> 拓展插件 [{plugin_name}] 已导入 {loaded_count} 个模块')


# 消息处理装饰器
def _message_preprocessor(func):
    mp = nonebot.message.MessagePreprocessor(func)
    nonebot.message.MessagePreprocessorManager.add_message_preprocessor(mp)
    return func


# 处理消息
async def _process_message(bot: YuiChyan, event: CQEvent):
    for _trigger in trigger_chain:
        for service_func in _trigger.find_handler(event):

            # 校验是否需要@触发
            if service_func.only_to_me and not event['to_me']:
                continue

            # 校验@的人是否是自己 | 如果@别人就不处理
            message_: Message[MessageSegment] = event.message
            seg_first: MessageSegment = message_[0]
            if seg_first.type == 'at' and str(seg_first.data['qq']) != str(event.self_id):
                continue

            # 如果有群ID
            if event.group_id:
                group_id = int(event.group_id)
                # 判断是否有授权
                if ENABLE_AUTH and service_func.sv.need_auth and group_id not in auth_db_:
                    continue
                # 群消息判断是否启用服务
                if not service_func.sv.judge_enable(group_id):
                    continue

            service_func.sv.logger.info(f'消息ID [{event.message_id}] 触发服务 [{service_func.__name__}]')
            try:
                await service_func.func(bot, event)
            except nonebot.command.SwitchException:
                continue
            except nonebot.message.CanceledException:
                raise
            except Exception as e:
                service_func.sv.logger.error(f'消息ID [{event.message_id}] 触发服务 [{service_func.__name__}] 出错：'
                                             f'{type(e)} {str(e)}')
                service_func.sv.logger.exception(e)
