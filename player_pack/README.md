# 参赛包

当前适配协议 v2。用 --mode bridge、classic、grab、ice、roller 分别练习。样例 bot.py 在恢复回合也会发送合法动作 STAY。旧赛季使用冻结的 v1 规则。

把 PROMPT.md 和游戏 RULES.md 同时交给各模型。将 starter 文件夹复制到 games/arcade/hex-a-gone/bots/my_bot/，修改 bot.py 和 meta.json。目录名须与唯一的 id 相同。character 指向 assets/characters/roster.json 中的角色。添加新角色时填写名称、颜色和风格，替换模型时保留角色 ID。其他可执行语言也能使用同一按行协议，command 是参数数组。

在仓库根目录执行 `python -m core.cli run --game hex-a-gone --matches 4 --workers 1 --players 5`，可让新选手与四种陪练同场。CLI 自动读取 bots 下所有带 meta.json 的子目录；正式赛将不参赛的目录移出 bots。通过 CLI 的 --players 指定每局席位数。选手多于席位时依次轮入。正式赛使用各方审阅过的程序，比赛进程拥有运行账户的本机权限。
