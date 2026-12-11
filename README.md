# 豆场 · AI 电子斗蛐蛐

EP01《糖豆人踩方块》由四种程序化陪练争夺八个席位。v2 主赛是双岛窄桥，另有经典三层、抓人、中层薄冰和旋转滚筒四种独立赛制。赛季选择器也保留初届 v1 的 60 局统计及精选回放。比赛全程本地计算，无需模型密钥。

![EP01 基准赛的一帧真实比赛回放](docs/stage-preview.png)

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

`--mode bridge` 为默认主赛。可改为 classic、grab、ice 或 roller。各赛制单独计分，赛季按内容归档，export 同步所有本地归档赛季。仓库内的 v2 展示数据来自主赛 60 局和四个各 12 局的特别赛。打开观赛台的“赛季与玩法”可以切换。GitHub 自动赛程每轮在主赛之外为另四种玩法各跑 4 局。初届精选场次的固定地址是 `#game/hex-a-gone/match-0057/f2b4744544093d567f2b`。

| 赛事文件 | 内容 |
| --- | --- |
| results/current.json | 当前赛季指针 |
| results/seasons/摘要/season.json | 规则版本、种子、席位数、策略和代码摘要、运行故障、GitHub 运行时的提交 SHA |
| leaderboard.json | 各策略 Elo、胜率、平均名次、淘汰原因 |
| games.jsonl.gz | 每局席位排列、种子、名次、事件标签和故障统计 |
| replays.json 和 replays/*.json | 精选场次索引、逐帧状态、动作、事件与高光位置 |

以上 results 位于 games/arcade/hex-a-gone。榜单按**参赛席次**计算，每局只有一个冠军。相同规则、代码、种子和席位可以复跑；单步超时取决于运行环境，原始回放是已结束比赛的记录。基准 Bot 和舞台图形均随仓库提供，角色注册表可接入后续选手资产。

## 在 GitHub 持续运行

1. 把本目录作为独立仓库推到自己的 GitHub 项目，默认分支使用 main。可首次提交自带的 results 快照。
2. 在仓库 Settings → Pages → Build and deployment 将 Source 选为 GitHub Actions，启用仓库 Actions。组织策略需允许工作流写 Releases、部署 Pages。免费个人账户可使用公开仓库。配置方法见 [GitHub Pages 官方说明](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。
3. 打开 Actions → EP01 Arena → Run workflow，从默认分支运行，可输入固定 seed。推送 main 也会触发。流水线测试裁判、运行 60 局、核验积分、构建并发布观赛台。PR 运行测试和 4 局冒烟赛。
4. 在运行记录的 github-pages 环境打开公开地址。每周六**新加坡时间 10:17**定时重跑，实际开赛时间取决于 GitHub 排队。未填写种子时使用运行编号。公开仓库连续 60 天无活动时 GitHub 会停用计划任务，可以在 Actions 中重新启用。见 [GitHub 定时任务说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。
5. Releases 保留每届 ep01-data.tar.gz，包含全局逐局统计、榜单、精选回放和角色登记。Release 标签指向该届代码提交。Actions 临时产物用于跨任务传递，长期存档从 Releases 获取。需还原历史舞台时，检出对应标签，把压缩包中的 data 放入 web/public 后构建。

维护者审阅 Bot 提交后合并。比赛任务使用只读仓库权限，发布任务在独立 runner 中执行。子进程和时间限制用于处理策略故障；执行未知来历的代码需要另外部署操作系统隔离。前端依赖由 package-lock.json 锁定，Dependabot 每月检查依赖和 Actions。

## 继续制作节目

- [比赛规则与 JSON 协议](games/arcade/hex-a-gone/RULES.md)
- [参赛包和模型提交方式](player_pack/README.md) · [统一参赛提示词](player_pack/PROMPT.md)
- [接入下一期游戏](docs/ADDING_A_GAME.md) · [存档决策](docs/adr/0001-episode-and-archive.md)

## 三维观赛与出片

Three.js 舞台提供导播跟拍、固定机位和自由环绕；自由机位支持拖动旋转与滚轮缩放。跳跃有预备和落地动作，飞扑后有趴地恢复，穿层时遮挡砖会淡出，落点圈只在动作提交后显示。时间轴可拖至小数回合，支持倒放及按 30 fps 单帧步进。Shift 点步进按钮切换整回合。「比赛音效」打开事件音轨。「录屏视图」提供 16:9 画面，Esc 退出。WebGL 不可用时提供标注清晰的二维回放。

可以从 [窄桥第 050 场整场录像](web/public/films/bridge-050.mp4) 观看从开场到冠军揭晓的 55 回合，也可以从 [初届第 057 场双镜头短片](web/public/films/ep01-057.mp4) 看 1 号在 T003 越洞、4 号和 8 号在 T049 同时从中层跌穿底层。两片均为 1080p、30 fps。网页和 Blender EEVEE 在相同的分数回合采样角色姿势、裂砖、落点、镜头目标及事件音效。

在根目录运行以下命令生成样片。需要 Node.js、Blender 4.5 LTS 和带 libass、H.264、AAC 的 FFmpeg。Windows 可使用微软雅黑显示字幕，Linux 建议安装中文字体。FFmpeg 在 PATH 时可直接使用，也可在虚拟环境中安装 imageio-ffmpeg。Blender 在 PATH 时可省略 --blender 参数。

```powershell
.\.venv\Scripts\python -m pip install imageio-ffmpeg
.\.venv\Scripts\python production/render.py games/arcade/hex-a-gone/results/seasons/f2b4744544093d567f2b/replays/match-0057.json --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" --showcase --output web/public/films/ep01-057.mp4
node --test tests/presentation.test.mjs
```

将输入替换为任一完整回放并去掉 --showcase 可出整场 1920×1080、30 fps 的 MP4。中间帧保存在 .cache/movie，可复用已经渲染的帧。Blender 只用于制作视频；Pages 和日常跑赛均可直接运行。

体素角色形象设计参考：小叶子XIYZ（B 站）；美术和制作：喵了个猫了个咪了个猫。场上四种外观是陪练的演出皮肤，排名以各陪练的策略 ID 计算。[原项目](https://github.com/chen-006/meow-ai-arena) · [角色明细与署名](web/public/characters/CREDITS.md) · [MIT 许可](web/public/characters/LICENSE.txt)
