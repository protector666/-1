# EP01 统一参赛任务

为《糖豆人踩方块》编写一个在 Python 3.11+ 运行的独立策略 bot.py，目标是在公开规则下尽量获得更高名次。阅读 games/arcade/hex-a-gone/RULES.md。用 player_pack/starter/bot.py 验证启动握手和每回合通信，再与四个内置陪练对赛。

当前协议为 v6。每次读到自己的物理观察才输出一次动作。使用两脚支撑、实际速度、砖块消失帧和邻近身体规划路径。普通前跳根据离地速度前倾，飞扑压低身体。可读取 jumpAge、brake、compression、slope，提前安排制动和侧坡落脚。判断 canJump、cd、held、recovery 后输出跳或扑，抓人赛另查 grabEnabled 和 grabCd。用 drumSpeed 和 brickLifetime 预测筒面及到期时间。薄冰中层根据 iceStep 和 iceRemaining 判断耐久。滚筒只允许外侧支撑，内壁无法自救。薄冰受载荷和冲击影响，各赛制独立计分。

每回合限时 50ms，使用标准库。只根据观察和公开种子决策。无需网络、外部模型、系统时钟、读取对手文件或跨局存储。仅向 stdout 写协议消息。对所有模型使用同一规则和测试入口。

随提交提供策略说明、角色 ID、模型的准确版本，以及实际使用的工具和开发时长。主办方在开赛前统一宣布提交截止时间和工具条件。冻结 bot.py 和 meta.json 后再运行正式赛。
