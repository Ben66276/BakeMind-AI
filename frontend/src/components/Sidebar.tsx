"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  ShoppingBag,
  Package,
  BrainCircuit,
  MessageSquare,
} from "lucide-react";

const navigationGroups = [
  {
    title: "经营管理",
    items: [
      {
        name: "经营驾驶舱",
        href: "/",
        icon: LayoutDashboard,
      },
      {
        name: "商品经营分析",
        href: "/products",
        icon: ShoppingBag,
      },
      {
        name: "库存智能分析",
        href: "/inventory",
        icon: Package,
      },
    ],
  },
  {
    title: "智能决策",
    items: [
      {
        name: "智能决策中心",
        href: "/decisions",
        icon: BrainCircuit,
      },
      {
        name: "AI 经营助手",
        href: "/assistant",
        icon: MessageSquare,
      },
    ],
  },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">B</div>
        <div>
          <h2>BakeMind AI</h2>
          <span>智能经营决策平台</span>
        </div>
      </div>

      <div className="nav-menu">
        {navigationGroups.map((group) => (
          <div key={group.title}>
            <p className="nav-title">{group.title}</p>

            {group.items.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`nav-item ${active ? "active" : ""}`}
                >
                  <Icon size={18} />
                  <span>{item.name}</span>
                </Link>
              );
            })}
          </div>
        ))}
      </div>

      <div className="sidebar-bottom">
        <div className="system-status">
          <span className="status-dot" />
          <span>系统运行正常</span>
        </div>

        <div className="company-info">
          <div className="company-avatar">麦</div>
          <div>
            <strong>麦香时刻烘焙</strong>
            <span>企业管理端</span>
          </div>
        </div>
      </div>
    </aside>
  );
}