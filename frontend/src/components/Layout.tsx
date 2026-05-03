import type { ReactNode } from "react";

const navItems = [
  { href: "#/", label: "热搜榜" },
  { href: "#/notes", label: "帖子库" },
  { href: "#/risks", label: "风险舆情" },
  { href: "#/evaluation", label: "实验评估" },
  { href: "#/pipeline", label: "智能体流水线" },
  { href: "#/daily", label: "日报摘要" }
];

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">SEU</div>
          <div>
            <h1>东南大学热搜榜</h1>
            <p>多模态智能体挖掘系统</p>
          </div>
        </div>
        <nav>
          {navItems.map((item) => (
            <a key={item.href} href={item.href}>
              {item.label}
            </a>
          ))}
        </nav>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
