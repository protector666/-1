# EP01-S4 赛事台角色

[角色分配](../web/src/renderers/s4Cast.ts)只在本地赛事台按 S4 选手 ID 和身份生效。外观与参赛账号、实际模型版本无关。存档中的模型、选手程序和裁判观察保持原样。旧赛季沿用各自的回放入口。

| 选手 | 造型 | 模型来源 |
| --- | --- | --- |
| DeepSeek | 蓝鲸发饰、冰蓝长发 | 随附 deepseek |
| 千问 | 浅紫长辫、银白头带 | 本地 jade |
| 豆包 | 栗色短发、红色运动帽 | 本地 pepper |
| Grok | 金色马尾、黑色耳机 | 本地 bolt |
| Claude | 杏色长发、眼镜和书 | 随附 fable |
| Kimi | 银白短发、星轨披肩 | 本地 eclipse |
| GPT 免费 | 浅薄荷短发、绿白发饰 | 随附 sol |
| Gemini 免费 | 彩虹短发 | 用户提供 gemini_hydrogen |
| GPT 嘉宾 | 薄荷发髻、金簪、绿白团扇 | 随附 qwen 改色 |
| Gemini 嘉宾 | 彩虹长发 | 用户提供 gemini_carbon |

陪练从 8 套机器人外观中抽取。场次 ID 和种子决定洗牌顺序，按当场选手 ID 排序后发放，同场不重复。重播、倒放以及只交换出生位时保持原分配。二维备用画面使用同一套颜色和嘉宾星标。

## 出处与授权

角色形象设计参考：小叶子XIYZ（B 站）；美术和制作：喵了个猫了个咪了个猫。新形象参考自小叶子XIYZ 的设计，由节目组制作。

项目已有的六个 GLB 来自 [meow-ai-arena](https://github.com/chen-006/meow-ai-arena)，沿用随附的 [MIT 许可](../web/public/characters/LICENSE.txt) 与[署名](../web/public/characters/CREDITS.md)。角色配色和大小版分配参考[体素角色](https://github.com/chen-006/meow-ai-arena/blob/main/characters/README.md)、[立绘](https://github.com/chen-006/meow-ai-arena/blob/main/art/README.md)和[第 11 集名单](https://github.com/chen-006/meow-ai-arena/blob/main/characters/boomerang/README.md)。席位的免费或嘉宾身份由本项目赛制决定。

[四套新赛服、两套备用赛服和八套陪练](../web/src/renderers/relayModels.ts)由本项目用 Three.js 方块几何绘制，没有引入其他上游模型或立绘文件。[头像条](../web/src/s4-portraits.png)由这批模型本地渲染，含六个随附模型的画面，随项目保留原始署名和许可。尺寸为 1280 × 128，从左到右按 athletes 的键顺序各占 128 像素。原有角色的授权信息在赛事台「角色形象与授权」中可查看。

## 回归检查

安装过 web 依赖后，在仓库根目录执行 `node --experimental-strip-types --test web/tests/*.test.mjs tests/*.test.mjs`。覆盖角色对应、陪练抽取、重播一致性、模型关节与旧赛季回退。
