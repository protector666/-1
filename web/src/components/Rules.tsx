import { useEffect, useRef } from "react";
import { Icon } from "../Icons";

export function Rules({ close }: { close: () => void }) {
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
          4–8 名选手从顶层外圈出发。三层场地各有 91
          块六边形砖。底层失足或走出边界即淘汰。
        </dd>
        <dt>02　所有人同时行动</dt>
        <dd>
          每回合可原地停留、沿六个方向移动一格，或跳至两格外。跳跃后需要等待四个完整回合。
        </dd>
        <dt>03　砖块正在消失</dt>
        <dd>
          踩过的完整砖在两个回合后消失。多人落到同一块砖上会加快塌陷。脚下踏空时，会连续跌落至有砖的一层。
        </dd>
        <dt>04　排名与席位</dt>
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
