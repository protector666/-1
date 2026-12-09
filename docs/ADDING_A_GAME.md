# 增加下一期游戏

1. 在仓库根目录执行 `python -m core.cli new-game --category strategy --id my-game --name 我的游戏`。草稿会出现在大厅。重复 ID 会被拒绝。
2. 完成游戏目录的 RULES.md 和 engine.py。模块暴露 `Engine(seed, lineup)` 和 `highlights(frames)`。lineup 为按席位排列的 Bot ID，可重复。Engine 暴露 tick、done、frame()、observation()、step(actions, faults)、standings()。裁判维护自己的状态。参照第一期的完整实现。
3. frame() 返回包含 tick 和 players 的 JSON 字典，以及游戏专属字段。observation() 提供结算前相同的全局观察，裁判适配器给每人追加 you。每位玩家至少含 seat、bot、alive。模块的 validate(action, player) 验证回复，非法回复统一回退为 STAY。step 接收席位到动作、错误原因的映射，处理 timeout_limit 并返回事件。standings() 输出按名次排序的 seat、bot、rank、reason。highlights() 返回 tick 与 tag 的列表。
4. 在 bots/<id>/ 放置 meta.json 与实现，设置 manifest 的席位范围、默认人数、名称、版本，并把 status 改为 active。运行 list、run、score，检验种子复现。
5. web/src/renderers/index.ts 按游戏 ID 注册 Canvas 渲染器。当前观赛台内的楼层视角、席位状态、规则弹窗和场地说明专属首期；玩法不同的第二期应提供自己的观赛组件。通用目录 API、榜单、导出格式和赛事归档可复用。
6. 添加玩法测试。变更协议或影响成绩的规则时更新 manifest 版本与参赛包。GitHub 工作流目前调度 EP01，为新一期增加对应 run 参数后才会定期跑赛。
