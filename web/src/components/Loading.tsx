import { useEffect, useState } from "react";

export function useLoad<T>(fn: () => Promise<T>, key: string) {
  const [state, set] = useState<{ key: string; value?: T; error?: boolean }>({
    key: "",
  });
  useEffect(() => {
    let mounted = true;
    fn()
      .then((value) => {
        if (mounted) set({ key, value });
      })
      .catch(() => {
        if (mounted) set({ key, error: true });
      });
    return () => {
      mounted = false;
    };
  }, [key]);
  return state.key === key ? state : { key };
}
export function Loading({ error }: { error?: boolean }) {
  return (
    <div className="notice">
      {error
        ? "赛事数据读取失败。请确认已导出赛事文件，或刷新重试。"
        : "正在读取比赛数据…"}
    </div>
  );
}
