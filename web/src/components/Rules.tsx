import { useEffect, useRef } from "react";
import { Icon } from "../Icons";

export function Rules({ close,version }: { close: () => void;version?:string }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="dialog-top">
        <i className="tile-icon">
          <Icon name="book" />
        </i>
        <h2>踩方块规则手册</h2>
        <button className="tool" onClick={close} aria-label="关闭规则">
          <Icon name="close" />
        </button>
      </div>
      {Number(version?.split(".")[0])>=3?<dl className="rules">
        {Number(version?.split(".")[0])>=4&&<><dt>身体与脚步</dt><dd>助跑前跳继承实际移动方向，飞扑压低身体。反向或急停先伸脚制动。滚筒上按脚下坡度向高侧补偿，脚滑时仍会失足。</dd></>}
        {Number(version?.split(".")[0])>=5&&<><dt>滚筒外壁</dt><dd>仅外表面可承重。掉进筒内会穿过内壁，低于 −4.3 米淘汰。救步期间主动起跳单独标记。</dd></>}
        <dt>错开行动</dt><dd>裁判每秒记录 60 帧。每席每 0.2 秒改变一次移动意图，决策时机按种子错开。起跳、飞扑、抓人和落地保留身体惯性。</dd>
        <dt>双脚支撑与救步</dt><dd>一块砖可以承载多人。斜碰、正面冲撞和后排推挤会产生不同的冲量。失衡时，一只脚会尝试踩向附近砖面。</dd>
        <dt>消失与承重</dt><dd>普通场首次承重后 58 帧到期，到期帧先移除砖再求解落脚。薄冰累计所有脚底的载荷和落地冲击。{Number(version?.split(".")[0])>=6?"薄冰在 4、8、12 点损伤时逐级破裂。滚筒转速约 0.23 rad/s，砖块首次承重 5 秒后消失。":"滚筒砖 58 帧到期，转速约 0.40 rad/s。"}</dd>
        <dt>决胜</dt><dd>剩一人或 30 秒封顶。依次比较存活、淘汰时间、楼层、不同踩砖数和种子顺序。</dd>
      </dl>:<dl className="rules">
        <dt>01　最后一颗豆获胜</dt>
        <dd>
          4–8 名选手争夺最后一个落脚点。三层赛从顶层出发。{version!=="1.0.0"&&"窄桥场由两片砖区和一条桥组成。滚筒决赛在旋转的单层筒面上开场。"}
        </dd>
        <dt>02　所有人同时行动</dt>
        <dd>
          每回合可原地停留、沿六个方向移动一格，或跳至两格外。跳跃后需要等待四个完整回合。
        </dd>
        <dt>03　砖块正在消失</dt>
        <dd>
          踩过的完整砖在两个回合后消失。多人落到同一块砖上会加快塌陷。脚下踏空时，会连续跌落至有砖的一层。
        </dd>
        {version!=="1.0.0"&&<><dt>04　飞扑与特别赛</dt><dd>飞扑可以跨到三格外，与跳跃共用四回合冷却，落地后须原地恢复一回合。抓人赛能短抓相邻选手一拍，双方随后免抓两回合。中层薄冰每个落脚席位消耗一点耐久。滚筒每三回合转一排，必须赶在坡面滑出安全区前移动。</dd></>}
        <dt>排名与席位</dt>
        <dd>
          同回合出局按踩过的不同砖数、种子顺序排名。400
          回合封顶后，幸存者先比较楼层和可达面积。基准赛中每种策略默认占两个独立席位，按席位统计胜率。
        </dd>
      </dl>}
      <button className="primary" onClick={close}>
        返回观赛台
      </button>
    </dialog>
  );
}
