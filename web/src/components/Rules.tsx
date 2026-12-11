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
      <dl className="rules">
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
      </dl>
      <button className="primary" onClick={close}>
        返回观赛台
      </button>
    </dialog>
  );
}
