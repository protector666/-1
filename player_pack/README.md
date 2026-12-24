# 参赛包

EP01-S4 免费八人冠军赛和嘉宾挑战赛共用 [EP01.txt](EP01.txt) 和[本地赛事台](../docs/ep01-desk.md)，主办方统一代测。下面的说明面向有本地开发环境的受信任参赛者。

当前适配协议 v6。每名选手每 0.2 秒收到自己的观察，其余时间延续已有移动意图。先读取 canJump、cd、recovery、held，再决定是否跳跃或飞扑。可从 jumpAge、brake、compression 和 slope 读取腾空、制动、落脚和坡面信息。用 drumSpeed 和 brickLifetime 预测筒面及到期时间。薄冰中层根据 iceStep 和 iceRemaining 判断耐久。滚筒只允许外侧承重，进入内侧不能借力。用 --mode bridge、classic、grab、ice、roller 分别练习。旧赛季按 v1、v2、v3、v4、v5 原始记录回放。

把 PROMPT.md 和游戏 RULES.md 同时交给各模型。将 starter 文件夹复制到 games/arcade/hex-a-gone/bots/my_bot/，修改 bot.py 和 meta.json。目录名须与唯一的 id 相同。character 指向 assets/characters/roster.json 中的角色。添加新角色时填写名称、颜色和风格，替换模型时保留角色 ID。其他可执行语言也能使用同一按行协议，command 是参数数组。

在仓库根目录执行以下命令。第一条让新选手与四种默认陪练同场。第二条只允许 `kind: "entrant"` 的选手参赛，每名选手每局最多一席，至少要有四名不同选手。选手多于席位时依次轮入。正式赛使用各方审阅过的程序，比赛进程拥有运行账户的本机权限。

```powershell
python -m core.cli run --game hex-a-gone --matches 4 --workers 1 --players 5 --bots my_bot edge_conserver island_cutter random_walker space_maximizer
python -m core.cli run --game hex-a-gone --matches 8 --workers 1 --entrants-only
```

默认发现 bots 下带 meta.json 的目录，跳过 `optIn: true` 的选手。用 `--bots` 列出指定 ID 可显式选择，名单按 ID 排序。搭配 `--entrants-only` 时，混入陪练会报错。探路豆和抢拍豆是自选陪练。

登记三维角色时，roster.json 的 model 填写 web/public/characters 下的 GLB 文件名（不带扩展名）。同一角色可绑定不同的 Bot ID。新模型需附来源、署名与许可证。赛季分别固定角色资料、模型文件和策略摘要。未配置模型时网页显示回退提示并使用二维回放，视频导出会指出缺失的模型。
