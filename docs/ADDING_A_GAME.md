# 增加下一期游戏

1. 在仓库根目录执行 `python -m core.cli new-game --category strategy --id my-game --name 我的游戏`。草稿会出现在大厅。重复 ID 会被拒绝。
2. 完成游戏目录的 RULES.md 和 engine.py。模块暴露 `Engine(seed, lineup)` 和 `highlights(frames)`。lineup 为按席位排列的 Bot ID，可重复。Engine 暴露 tick、done、frame()、observation()、step(actions, faults)、standings()。裁判维护自己的状态。参照第一期的完整实现。
3. frame() 返回包含 tick 和 players 的 JSON 字典，以及游戏专属字段。observation() 提供结算前相同的全局观察，裁判适配器给每人追加 you。每位玩家至少含 seat、bot、alive。模块的 validate(action, player) 验证回复，非法回复统一回退为 STAY。step 接收席位到动作、错误原因的映射，处理 timeout_limit 并返回事件。standings() 输出按名次排序的 seat、bot、rank、reason。highlights() 返回 tick 与 tag 的列表。
4. 在 bots/<id>/ 放置 meta.json 与实现，设置 manifest 的席位范围、默认人数、名称、版本，并把 status 改为 active。运行 list、run、score，检验种子复现。
5. 在 web/src/episodes.tsx 按游戏 ID 登记 Watch、Rules 组件。没有登记的游戏可显示本届成绩和历史赛季选择器。EP01 的三维场地、楼层和二维渲染入口由首期组件独立使用。以后各期的观赛台可自带画面与时间轴。
6. 提供 replay_engine(record) 按版本创建历史裁判。每场的 inputs 日志只记录发生决策或故障的帧。用 python -m core.cli reconstruct 加赛季路径、比赛 ID 复算，保留旧裁判。
7. 添加玩法测试。变更协议或影响成绩的规则时更新 manifest 版本与参赛包。python -m core.cli schedule --episode 01 读取该期唯一启用游戏及其非默认模式，默认模式最后开赛。新增一期需独立设置调度期号、发布包和历史索引的名称，避免与首期混用。

需要错时输入的裁判可实现 `decision_seats()`，返回下一次物理推进前应收到观察的席位序列。空序列时调度器直接推进。普通回合制裁判继续使用同步输入。提供 `stepHz` 的裁判按固定频率归档实际运动，精选回放使用 `.json.gz`；目录导出同时提供每个赛季的压缩格式标志。
