"""Alpaca 的只读网络访问。只发 GET，只连两台读取主机：模拟盘账户地址和行情数据地址；没有任何交易类请求。

凭证：环境变量 ALPACA_API_KEY、ALPACA_SECRET_KEY（或 APCA_API_KEY_ID、APCA_API_SECRET_KEY），其次
<data_root>/secrets/alpaca.env，最后项目根目录的 .env。
凭证不打印、不写日志；出错时的消息不带请求头。
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .webull import read_env_file

PAPER_HOST = "paper-api.alpaca.markets"
DATA_HOST = "data.alpaca.markets"              # 行情数据（2026-12-08 起：SPY、QQQ 的 IEX 5 分钟线）
HOSTS = (PAPER_HOST, DATA_HOST)
# 全部是读取类端点：名字 -> (主机, 路径, 固定参数)
ENDPOINTS = {"positions": (PAPER_HOST, "/v2/positions", {}),
             "orders_open": (PAPER_HOST, "/v2/orders", {"status": "open", "nested": "false", "limit": "500"}),
             "orders_all": (PAPER_HOST, "/v2/orders", {"status": "all", "nested": "false", "limit": "500", "direction": "desc"}),
             "fills": (PAPER_HOST, "/v2/account/activities/FILL", {"page_size": "100", "direction": "desc"}),
             "stock_bars": (DATA_HOST, "/v2/stocks/bars", {"timeframe": "5Min", "feed": "iex", "adjustment": "raw",
                                                           "limit": "10000"})}


class AlpacaError(Exception):
    pass


def credentials(project_root: Path, env: dict | None = None, secrets_dir: Path | None = None) -> tuple[str, str] | None:
    """顺序：环境变量 > <data_root>/secrets/alpaca.env > 项目根目录的 .env。"""
    env = os.environ if env is None else env
    files = ([read_env_file(Path(secrets_dir) / "alpaca.env")] if secrets_dir else []) + \
        [read_env_file(Path(project_root) / ".env")]
    for k, s in (("ALPACA_API_KEY", "ALPACA_SECRET_KEY"), ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY")):
        key = env.get(k) or next((f.get(k) for f in files if f.get(k)), None)
        sec = env.get(s) or next((f.get(s) for f in files if f.get(s)), None)
        if key and sec:
            return key, sec
    return None


class RestTransport:
    """只发 GET，只连白名单主机上的登记端点。密钥不打印、不写日志。"""

    def __init__(self, key: str, secret: str, timeout: int = 15):
        self._headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret, "Accept": "application/json"}
        self._timeout = timeout

    def get(self, name: str, params: dict | None = None):
        """读取一个登记的端点。params 只能补充查询参数，不能改主机和路径。"""
        if name not in ENDPOINTS:
            raise AlpacaError(f"不是登记的读取端点：{name}")
        host, path, fixed = ENDPOINTS[name]
        if host not in HOSTS:
            raise AlpacaError(f"主机不在白名单：{host}")
        q = {**fixed, **{k: v for k, v in (params or {}).items() if v is not None}}
        url = f"https://{host}{path}" + ("?" + urllib.parse.urlencode(q) if q else "")
        req = urllib.request.Request(url, headers=self._headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                return json.loads(resp.read().decode("utf-8")), int(time.time())
        except Exception as e:  # noqa: BLE001 — 网络和鉴权错误统一成读取失败；不带请求头
            raise AlpacaError(f"Alpaca 读取失败（{name}）：{type(e).__name__}") from None
