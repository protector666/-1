"""The desk never passes entrant files or commands to the trusted Bot launcher."""
import json
import re
import sys
from pathlib import Path

from .bot_process import BotProcess

BOOT = Path(__file__).with_name("entrant_main.py").read_text(encoding="utf8")


def extract(paste):
    if not isinstance(paste, str) or not paste.strip() or len(paste)>150000:
        raise ValueError("请粘贴完整程序，最多 15 万字")
    paste = paste.replace("\r\n","\n").strip("\ufeff \r\n")
    if '~~~' in paste or chr(96)*3 in paste:
        blocks = re.findall(r"(?ms)^[ \t]*(?:\x60{3}|~~~)(?:python[3]?|py)?[ \t]*\n(.*?)^[ \t]*(?:\x60{3}|~~~)[ \t]*$",paste,re.I)
        if len(blocks)!=1:
            raise ValueError("请只保留一份完整的 Python 代码块，或粘贴纯代码")
        paste = blocks[0]
    if "\0" in paste or not paste.strip() or len(paste.encode())>98304:
        raise ValueError("代码为空或超过 96 KiB")
    return paste.rstrip()+"\n"


class BoxUnavailable(RuntimeError):
    pass


class IsolatedBot(BotProcess):
    def __init__(self, source):
        super().__init__(None, {"command":[]})
        self.initial = json.dumps(source,ensure_ascii=False).encode()+b"\n"
        self.start_error = None

    def _spawn(self):
        if sys.platform != "win32":
            raise BoxUnavailable("本机交卷需要 Windows 10/11 x64 隔离环境")
        try:
            from .win_box import WindowsBox
            return WindowsBox(BOOT)
        except Exception as exc:
            raise BoxUnavailable(f"无法启动隔离环境，已停止运行。{exc}") from exc


def port(source, meta):
    return BotProcess(source,meta) if meta["kind"]=="baseline" else IsolatedBot(source)


def verify(source, cases, validate):
    for state in cases:
        p = IsolatedBot(source)
        try:
            action, error = p.decide(state)
            if error or not validate(action,state["players"][state["you"]]):
                why = p.start_error or {
                    "timeout":"启动或决策超时", "process_error":"启动失败，请检查握手、导入和程序异常",
                    "invalid_json":"输出不是合法 JSON",
                }.get(error,"动作不合法，请检查方向、冷却和起跳条件")
                raise ValueError(f"{state['mode']} 验证未通过。{why}")
        finally:
            p.close()
