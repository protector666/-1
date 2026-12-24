# 豆场 · AI 电子斗蛐蛐

EP01《糖豆人踩方块》默认由四种程序化陪练争夺八个席位。v6 的五种玩法共用一套 MuJoCo 三维物理裁判。每个席位每 0.2 秒获得一次决策机会，时机按种子错开。助跑前跳继承实际速度，急停和折返会伸脚制动。两脚独立承重，滚筒上的选手会向高侧调整姿态。

### EP01-S4 本地收卷与双榜

在 Windows 双击 [启动赛事台.cmd](启动赛事台.cmd)，使用 [聊天题包](player_pack/EP01.txt) 或分三段复制。每位选手四轮练习 245 场，含 40 场自选专项。十份 V4 封卷后，DeepSeek、千问、豆包、Grok、Claude、Kimi、GPT 免费、Gemini 免费八位选手先打 640 场冠军赛。随后两位订阅嘉宾 GPT 和 Gemini 打满 320 场挑战赛，每场另有六位免费选手轮换出场。两榜独立，可查分项、同场领先率、采访与回放，下载离线成绩单。[操作与验收说明](docs/ep01-desk.md)

### v6 滚筒、薄冰与战术对照

- 下载后用 Chrome 或 Edge 打开[离线双屏回放](web/public/films/v6-duel.html)，可在滚筒、薄冰、抓人之间切换。两侧共用进度条，左右方向键逐帧。也可在观赛台的「战术统计」查看截至当前帧的动作。
- [滚筒第 002 场全片](web/public/films/v6-roller-002.mp4) 中，06 号与 07 号在 9.77 秒相撞，10.15 秒同时救步站稳，15.52 秒决出冠军。
- [32 场陪练赛的复算、720 场节奏对照与 240 场薄冰复核](docs/v6-validation.md)。探路豆和抢拍豆仅参加指定名单试赛。正式赛可加 `--entrants-only` 排除所有陪练，详见[选手包](player_pack/README.md)。

### v5 实赛与前后对比

- [左右对照 · 19.70 秒](web/public/films/v5-compare.mp4) 在 0 秒看窄桥起跳，5.63 秒看滚筒外侧支撑，11.40 秒开始比较两场各自的终局。
- [原陪练复赛](web/public/films/v5-roller-003.mp4) 和 [新陪练复赛](web/public/films/v5-tactics-roller-003.mp4) 同为种子 4101 的滚筒第 003 场，前者固定原策略验证规则，后者验证新的走位和争砖。
- [版本、回放入口、复算与 1,800 场对照实验](docs/v5-validation.md)。v5 的 28 场存档中包括 8 场原陪练对照和 20 场新陪练赛。另行运行的对照实验不进榜。

### v4 实赛与动作对照

- [滚筒第 3 场全片](web/public/films/v4-roller-003.mp4) 中，04 号在 0.25–0.63 秒调整侧坡姿态，5.67 秒发生碰撞并完成救步。
- [窄桥第 4 场急停折返特写](web/public/films/v4-bridge-004-brake.mp4) 来自原赛第 374–440 帧。07 号在第 398 帧收到反向输入，并在第 412 帧沿来向的速度分量已经反转。
- [固定侧机位的三种起跳](http://127.0.0.1:8000/#jump-trial) 与 [v4 三人同砖的有无邻砖对照](http://127.0.0.1:8000/#contact-v4) 支持同步播放和逐帧检查。[回放时间点与五种玩法验收](docs/v4-motion-validation.md)

![同一次冲撞中，01 号分别踩到邻砖和踩空](docs/contact-trial.png)

### v3 三人同砖的对照试验

进入观赛台点击「三人救步对照」，两幅画面共享播放时钟与进度条。试验只改变邻砖的有无。当前测试种子下，第 31 帧后排撞到中间选手，第 32 帧中间选手撞到外侧。外侧选手在有砖一侧第 35 帧落脚，第 55 帧恢复平衡。另一侧同帧救步落空，随后跌落。试验结果单独展示。可用下面的命令重新生成页面读取的轨迹。

```powershell
.\.venv\Scripts\python -m games.arcade.hex-a-gone.contact_trial --output web/public/trials/contact.json
.\.venv\Scripts\python -m pytest -q tests/test_contact_trial.py tests/test_physics.py
```

## 本机开台

需要 Python 3.11+、Node.js 22.12+ 和 npm。在仓库根目录执行以下 PowerShell 命令。使用仓库随附的基准赛即可直接观看。

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m core.cli export
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\python -m core.cli serve
```

打开 [本机观赛台](http://127.0.0.1:8000)。同一服务提供网页和 [API 文档](http://127.0.0.1:8000/docs)。Linux / macOS 将 Python 路径替换为 .venv/bin/python。开发前端时保持 API 运行，在另一终端执行 `npm --prefix web run dev`，打开 Vite 打印的网址。

## 跑一届比赛

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m core.cli list
.\.venv\Scripts\python -m core.cli run --game hex-a-gone --matches 60 --workers 4 --seed 1001
.\.venv\Scripts\python -m core.cli score --game hex-a-gone
```

默认 8 席、4 种策略各派两席。用 --players 4 可以组织每种策略各一席的比赛。--keep 控制精选完整回放数量，默认最多 10 局。高光依据跳洞、连坠和同回合淘汰等实际事件筛选。重新跑赛后刷新本机观赛台即可读取新一届。纯静态部署需要再执行 export 和网页 build。

`--mode bridge` 为默认主赛。可改为 classic、grab、ice 或 roller。各赛制单独计分。v5 新陪练及历史 v4 各自每种玩法有 4 场实赛与 2 份精选完整回放。在「赛季与玩法」还可观看 v3 的 76 场、v2 的 108 场和 v1 的 60 场的精选回放。初届精选场次的固定地址是 `#game/hex-a-gone/match-0057/f2b4744544093d567f2b`。

| 赛事文件 | 内容 |
| --- | --- |
| results/current.json | 当前赛季指针 |
| results/seasons/摘要/season.json | 规则版本、种子、席位数、策略和代码摘要、运行故障、GitHub 运行时的提交 SHA |
| inputs/*.json.gz 与 models/ | v5 新陪练赛起，每局含可复算的动作与故障记录，模型按内容摘要固化 |
| leaderboard.json | 各策略 Elo、胜率、平均名次、淘汰原因 |
| games.jsonl.gz | 每局席位排列、种子、名次、事件标签和故障统计 |
| replays.json 和 replays/*.json 或 *.json.gz | 精选场次索引、逐帧状态、各席位实际输入时刻、事件与高光位置。物理回放使用 gzip |

以上 results 位于 games/arcade/hex-a-gone。榜单按**参赛席次**计算，每局只有一个冠军。相同规则、代码、种子和席位可以复跑；单步超时取决于运行环境，原始回放是已结束比赛的记录。基准 Bot 和舞台图形均随仓库提供，角色注册表可接入后续选手资产。

## 在 GitHub 持续运行

1. 把本目录作为独立仓库推到自己的 GitHub 项目，默认分支使用 main。可首次提交自带的 results 快照。
2. 在仓库 Settings → Pages → Build and deployment 将 Source 选为 GitHub Actions，启用仓库 Actions。组织策略需允许工作流写 Releases、部署 Pages。免费个人账户可使用公开仓库。配置方法见 [GitHub Pages 官方说明](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。
3. 打开 Actions → EP01 Arena → Run workflow，从默认分支运行，可输入固定 seed。推送 main 也会触发。流水线测试裁判、运行 60 局主赛和每种特别赛 4 局、核验积分、构建并发布观赛台。PR 运行测试和每种玩法 4 局冒烟赛。
4. 在运行记录的 github-pages 环境打开公开地址。每周六**新加坡时间 10:17**定时重跑，实际开赛时间取决于 GitHub 排队。未填写种子时使用运行编号。公开仓库连续 60 天无活动时 GitHub 会停用计划任务，可以在 Actions 中重新启用。见 [GitHub 定时任务说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。
5. 生产工作流从此前的 EP01 Release 读取已发布赛季，按目录摘要核对并合并到静态站。新赛季仍为默认入口。Releases 保留每届 ep01-data.tar.gz，包含全局逐局统计、榜单、精选回放和角色登记。Release 标签指向该届代码提交。Actions 临时产物用于跨任务传递，长期存档从 Releases 获取。需还原历史舞台时，检出对应标签，把压缩包中的 data 放入 web/public 后构建。

维护者审阅 Bot 提交后合并。比赛任务使用只读仓库权限，发布任务在独立 runner 中执行。子进程和时间限制用于处理策略故障；执行未知来历的代码需要另外部署操作系统隔离。前端依赖由 package-lock.json 锁定，Dependabot 每月检查依赖和 Actions。

## 继续制作节目

- [比赛规则与 JSON 协议](games/arcade/hex-a-gone/RULES.md)
- [三人同砖、到期落脚和换位公平性验收](docs/physics-validation.md)
- [参赛包和模型提交方式](player_pack/README.md) · [统一参赛提示词](player_pack/PROMPT.md)
- [接入下一期游戏](docs/ADDING_A_GAME.md) · [存档决策](docs/adr/0001-episode-and-archive.md)

## 三维观赛与出片

Three.js 舞台提供导播、固定和自由环绕机位。自由机位可拖动旋转和滚轮缩放。v3 网页和 Blender 使用同一份 60 Hz 实际位置、朝向与两脚轨迹，播放器支持慢放、倒放和单帧步进。碰撞、失衡和救步会出现在场内快讯与高光时间轴上。录屏视图为 16:9，Esc 退出。WebGL 不可用时提供二维回放。

[v3 窄桥第 006 场全场视频](web/public/films/physics-bridge.mp4) 使用 1080p、60 fps。以下命令从该场裁判记录重新出片，Blender 和 FFmpeg 的安装说明见下文。

```powershell
.\.venv\Scripts\python production/render.py games/arcade/hex-a-gone/results/seasons/c683d83d7cdadfc2aaf3/replays/match-0006.json.gz --output web/public/films/physics-bridge.mp4
```

可以从 [窄桥第 050 场整场录像](web/public/films/bridge-050.mp4) 观看从开场到冠军揭晓的 55 回合，也可以从 [初届第 057 场双镜头短片](web/public/films/ep01-057.mp4) 看 1 号在 T003 越洞、4 号和 8 号在 T049 同时从中层跌穿底层。两片均为 1080p、30 fps。网页和 Blender EEVEE 在相同的分数回合采样角色姿势、裂砖、落点、镜头目标及事件音效。

在根目录运行以下命令生成样片。需要 Node.js、Blender 4.5 LTS 和带 libass、H.264、AAC 的 FFmpeg。Windows 可使用微软雅黑显示字幕，Linux 建议安装中文字体。FFmpeg 在 PATH 时可直接使用，也可在虚拟环境中安装 imageio-ffmpeg。Blender 在 PATH 时可省略 --blender 参数。

```powershell
.\.venv\Scripts\python -m pip install imageio-ffmpeg
.\.venv\Scripts\python production/render.py games/arcade/hex-a-gone/results/seasons/f2b4744544093d567f2b/replays/match-0057.json --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" --showcase --output web/public/films/ep01-057.mp4
node --test tests/presentation.test.mjs
```

将输入替换为任一完整回放并去掉 --showcase 可导出整场 1920×1080 MP4。v1/v2 为 30 fps，v3 为 60 fps。中间帧保存在 .cache/movie，可断点继续渲染。Blender 仅在制作视频时使用。

体素角色形象设计参考：小叶子XIYZ（B 站）；美术和制作：喵了个猫了个咪了个猫。内置选手的外观是陪练的演出皮肤，排名以各陪练的策略 ID 计算。[原项目](https://github.com/chen-006/meow-ai-arena) · [角色明细与署名](web/public/characters/CREDITS.md) · [MIT 许可](web/public/characters/LICENSE.txt)
