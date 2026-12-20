"use client";

import { useEffect, useState } from "react";
import {
  Bell,
  RefreshCw,
  CalendarDays,
  TrendingUp,
  ShoppingCart,
  Tag,
  AlertTriangle,
  Store,
  Wallet,
  CheckCircle2,
  Clock,
  Sparkles,
  Check,
  X,
  BrainCircuit,
} from "lucide-react";
import Sidebar from "@/components/Sidebar";

const API_BASE = "http://127.0.0.1:8000/api/v1/decisions";

interface PricingItem {
  id: number;
  recommendation_no: string;
  store_name: string;
  product_name: string;
  batch_no: string;
  original_price: number;
  current_quantity: number;
  days_to_expiry: number;
  recommended_price: number;
  expected_sales_quantity: number;
  expected_revenue: number;
  expected_profit: number;
  decision_reason: string;
  status: number;
  selected_price?: number | null;
}

interface ReplenishmentItem {
  id: number;
  plan_no: string;
  store_name: string;
  product_name: string;
  current_stock: number;
  in_transit_stock: number;
  predicted_demand: number;
  safety_stock: number;
  suggested_quantity: number;
  suggested_purchase_cost: number;
  forecast_days: number;
  decision_reason: string;
  status: number;
}

type TabType = "pricing" | "replenishment";

function formatMoney(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 2,
  }).format(Number(value) || 0);
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
  }).format(Number(value) || 0);
}

function getStatusText(status: number) {
  const statusMap: Record<number, string> = {
    0: "待处理",
    1: "已采纳",
    2: "已拒绝",
    3: "已完成",
  };

  return statusMap[status] || "未知状态";
}

function StatusTag({ status }: { status: number }) {
  return (
    <span className={`decision-status status-${status}`}>
      {status === 0 ? (
        <Clock size={12} />
      ) : (
        <CheckCircle2 size={12} />
      )}
      {getStatusText(status)}
    </span>
  );
}

export default function DecisionsPage() {
  const [pricing, setPricing] = useState<PricingItem[]>([]);
  const [replenishment, setReplenishment] = useState<
    ReplenishmentItem[]
  >([]);

  const [activeTab, setActiveTab] = useState<TabType>("pricing");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [message, setMessage] = useState("");
  const [processingId, setProcessingId] = useState<number | null>(null);

  async function loadData() {
    setLoading(true);

    try {
      const [pricingRes, replenishmentRes] = await Promise.all([
        fetch(`${API_BASE}/pricing`, { cache: "no-store" }),
        fetch(`${API_BASE}/replenishment`, { cache: "no-store" }),
      ]);

      if (!pricingRes.ok || !replenishmentRes.ok) {
        throw new Error("决策数据加载失败，请检查后端服务。");
      }

      const pricingData = await pricingRes.json();
      const replenishmentData = await replenishmentRes.json();

      setPricing(
        Array.isArray(pricingData.recommendations)
          ? pricingData.recommendations
          : []
      );

      setReplenishment(
        Array.isArray(replenishmentData.plans)
          ? replenishmentData.plans
          : []
      );
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "数据加载失败，请稍后重试。"
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  async function approvePricing(item: PricingItem) {
    const input = window.prompt(
      `确认采纳「${item.product_name}」的定价建议。\n\n算法推荐价：${formatMoney(item.recommended_price)}\n请输入最终采纳售价：`,
      String(item.recommended_price)
    );

    if (input === null) return;

    const selectedPrice = Number(input);

    if (!Number.isFinite(selectedPrice) || selectedPrice <= 0) {
      setMessage("请输入有效的售价。");
      return;
    }

    setProcessingId(item.id);
    setMessage("");

    try {
      const response = await fetch(
        `${API_BASE}/pricing/${item.id}/approve`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            selected_price: selectedPrice,
          }),
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "采纳定价建议失败。");
      }

      setMessage(
        `已采纳「${item.product_name}」定价建议，最终售价 ${formatMoney(result.selected_price)}。`
      );

      await loadData();
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "采纳操作失败，请重试。"
      );
    } finally {
      setProcessingId(null);
    }
  }

  async function rejectPricing(item: PricingItem) {
    const confirmed = window.confirm(
      `确定拒绝「${item.store_name} - ${item.product_name}」的定价建议吗？`
    );

    if (!confirmed) return;

    setProcessingId(item.id);
    setMessage("");

    try {
      const response = await fetch(
        `${API_BASE}/pricing/${item.id}/reject`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "拒绝定价建议失败。");
      }

      setMessage(`已拒绝「${item.product_name}」定价建议。`);

      await loadData();
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "拒绝操作失败，请重试。"
      );
    } finally {
      setProcessingId(null);
    }
  }

  async function approveReplenishment(item: ReplenishmentItem) {
    const confirmed = window.confirm(
      `确定采纳以下补货计划吗？\n\n门店：${item.store_name}\n商品：${item.product_name}\n建议补货量：${formatNumber(item.suggested_quantity)} 件\n预计采购成本：${formatMoney(item.suggested_purchase_cost)}`
    );

    if (!confirmed) return;

    setProcessingId(item.id);
    setMessage("");

    try {
      const response = await fetch(
        `${API_BASE}/replenishment/${item.id}/approve`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "采纳补货计划失败。");
      }

      setMessage(
        `已采纳「${item.store_name} - ${item.product_name}」补货计划，建议补货 ${formatNumber(item.suggested_quantity)} 件。`
      );

      await loadData();
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "采纳补货计划失败，请重试。"
      );
    } finally {
      setProcessingId(null);
    }
  }

  async function rejectReplenishment(item: ReplenishmentItem) {
    const confirmed = window.confirm(
      `确定拒绝以下补货计划吗？\n\n门店：${item.store_name}\n商品：${item.product_name}\n建议补货量：${formatNumber(item.suggested_quantity)} 件`
    );

    if (!confirmed) return;

    setProcessingId(item.id);
    setMessage("");

    try {
      const response = await fetch(
        `${API_BASE}/replenishment/${item.id}/reject`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "拒绝补货计划失败。");
      }

      setMessage(
        `已拒绝「${item.store_name} - ${item.product_name}」补货计划。`
      );

      await loadData();
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "拒绝补货计划失败，请重试。"
      );
    } finally {
      setProcessingId(null);
    }
  }

  async function generatePricing() {
    if (!window.confirm("确定要生成新一批动态定价建议吗？")) {
      return;
    }

    setGenerating(true);
    setMessage("");

    try {
      const response = await fetch(`${API_BASE}/pricing/generate`, {
        method: "POST",
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "定价建议生成失败。");
      }

      setMessage(
        `定价建议生成完成，本次新增 ${result.created_count ?? 0} 条建议。`
      );

      await loadData();
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "定价建议生成失败。"
      );
    } finally {
      setGenerating(false);
    }
  }

  async function generateReplenishment() {
    if (!window.confirm("确定要生成新一批智能补货计划吗？")) {
      return;
    }

    setGenerating(true);
    setMessage("");

    try {
      const response = await fetch(
        `${API_BASE}/replenishment/generate`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "补货计划生成失败。");
      }

      setMessage(
        `补货计划生成完成，本次新增 ${result.created_count ?? 0} 条计划，预计采购金额 ${formatMoney(result.total_purchase_cost)}。`
      );

      await loadData();
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "补货计划生成失败。"
      );
    } finally {
      setGenerating(false);
    }
  }

  const totalPurchaseCost = replenishment.reduce(
    (sum, item) => sum + Number(item.suggested_purchase_cost || 0),
    0
  );

  const totalSuggestedQuantity = replenishment.reduce(
    (sum, item) => sum + Number(item.suggested_quantity || 0),
    0
  );

  const pendingPricing = pricing.filter(
    (item) => item.status === 0
  ).length;

  const pendingReplenishment = replenishment.filter(
    (item) => item.status === 0
  ).length;

  const storeBudgets = [
    "中央广场店",
    "大学城店",
    "社区店",
  ].map((storeName) => {
    const items = replenishment.filter(
      (item) => item.store_name === storeName
    );

    return {
      storeName,
      count: items.length,
      quantity: items.reduce(
        (sum, item) =>
          sum + Number(item.suggested_quantity || 0),
        0
      ),
      cost: items.reduce(
        (sum, item) =>
          sum + Number(item.suggested_purchase_cost || 0),
        0
      ),
    };
  });

  const maxBudget = Math.max(
    ...storeBudgets.map((item) => item.cost),
    1
  );

  return (
    <div className="dashboard">
      <Sidebar />

      <main className="main-content">
        <header className="topbar">
          <div>
            <div className="breadcrumb">
              智能决策 / 智能决策中心
            </div>
            <h1>智能决策中心</h1>
          </div>

          <div className="topbar-actions">
            <div className="date-label">
              <CalendarDays size={16} />
              智能定价 · 智能补货
            </div>

            <button className="icon-button" aria-label="通知">
              <Bell size={19} />
            </button>

            <button
              className="refresh-button"
              onClick={loadData}
              disabled={loading}
            >
              <RefreshCw
                size={16}
                className={loading ? "spinning" : ""}
              />
              刷新数据
            </button>
          </div>
        </header>

        <section className="welcome-row">
          <div>
            <h2>经营智能决策 👋</h2>
            <p>
              基于销售、库存和商品数据，为门店提供动态定价与补货建议。
            </p>
          </div>

          <div className="data-source">
            <span className="status-dot" />
            决策算法服务运行中
          </div>
        </section>

        {message && (
          <div className="decision-message">
            <AlertTriangle size={17} />
            <span>{message}</span>
            <button onClick={() => setMessage("")}>关闭</button>
          </div>
        )}

        <section className="metric-grid">
          <MetricCard
            title="定价建议"
            value={formatNumber(pricing.length)}
            icon={<Tag size={20} />}
            color="purple"
            description={`${pendingPricing} 条待处理建议`}
          />

          <MetricCard
            title="补货计划"
            value={formatNumber(replenishment.length)}
            icon={<ShoppingCart size={20} />}
            color="blue"
            description={`${pendingReplenishment} 条待处理计划`}
          />

          <MetricCard
            title="预计采购预算"
            value={formatMoney(totalPurchaseCost)}
            icon={<Wallet size={20} />}
            color="orange"
            description="当前补货计划预计采购成本"
          />

          <MetricCard
            title="建议补货总量"
            value={`${formatNumber(totalSuggestedQuantity)} 件`}
            icon={<TrendingUp size={20} />}
            color="green"
            description="当前补货计划建议采购数量"
          />
        </section>

        <section className="panel decision-store-panel">
          <div className="panel-header">
            <div>
              <h3>门店采购预算</h3>
              <p>各门店智能补货计划的采购金额分布</p>
            </div>
            <Store size={20} className="panel-icon" />
          </div>

          <div className="decision-store-grid">
            {storeBudgets.map((store) => (
              <div
                className="decision-store-card"
                key={store.storeName}
              >
                <div className="decision-store-title">
                  <Store size={16} />
                  <span>{store.storeName}</span>
                </div>

                <strong>{formatMoney(store.cost)}</strong>

                <div className="decision-store-meta">
                  <span>{store.count} 项计划</span>
                  <span>{formatNumber(store.quantity)} 件</span>
                </div>

                <div className="decision-progress">
                  <div
                    style={{
                      width: `${(store.cost / maxBudget) * 100}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="panel decision-main-panel">
          <div className="panel-header decision-header">
            <div>
              <h3>智能决策方案</h3>
              <p>查看算法生成的定价建议与补货计划</p>
            </div>

            <div className="decision-actions">
              {activeTab === "pricing" ? (
                <button
                  className="refresh-button"
                  onClick={generatePricing}
                  disabled={generating || loading}
                >
                  <Sparkles size={16} />
                  {generating ? "正在生成..." : "生成定价建议"}
                </button>
              ) : (
                <button
                  className="refresh-button"
                  onClick={generateReplenishment}
                  disabled={generating || loading}
                >
                  <Sparkles size={16} />
                  {generating ? "正在生成..." : "生成补货计划"}
                </button>
              )}
            </div>
          </div>

          <div className="decision-tabs">
            <button
              className={activeTab === "pricing" ? "active" : ""}
              onClick={() => setActiveTab("pricing")}
            >
              <Tag size={15} />
              动态定价建议
              <span>{pricing.length}</span>
            </button>

            <button
              className={
                activeTab === "replenishment" ? "active" : ""
              }
              onClick={() => setActiveTab("replenishment")}
            >
              <ShoppingCart size={15} />
              智能补货计划
              <span>{replenishment.length}</span>
            </button>
          </div>

          {loading ? (
            <div className="loading-box">
              <RefreshCw size={20} className="spinning" />
              正在加载决策数据...
            </div>
          ) : activeTab === "pricing" ? (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>门店</th>
                    <th>商品</th>
                    <th>库存批次</th>
                    <th>剩余库存</th>
                    <th>距离到期</th>
                    <th>原价</th>
                    <th>建议售价</th>
                    <th>预计销量</th>
                    <th>预计毛利</th>
                    <th>状态</th>
                    <th>操作</th>
                  </tr>
                </thead>

                <tbody>
                  {pricing.length > 0 ? (
                    pricing.map((item) => (
                      <tr key={item.id}>
                        <td>{item.store_name}</td>
                        <td className="product-name">
                          {item.product_name}
                        </td>
                        <td>{item.batch_no}</td>
                        <td>
                          {formatNumber(item.current_quantity)} 件
                        </td>
                        <td>
                          <span className="decision-risk-tag">
                            {item.days_to_expiry === 0
                              ? "今日到期"
                              : `${item.days_to_expiry} 天`}
                          </span>
                        </td>
                        <td>{formatMoney(item.original_price)}</td>
                        <td className="decision-price">
                          {formatMoney(item.recommended_price)}
                        </td>
                        <td>
                          {formatNumber(item.expected_sales_quantity)} 件
                        </td>
                        <td className="profit-text">
                          {formatMoney(item.expected_profit)}
                        </td>
                        <td>
                          <StatusTag status={item.status} />
                          {item.status === 1 &&
                            item.selected_price != null && (
                              <div className="selected-price">
                                采纳价：{formatMoney(item.selected_price)}
                              </div>
                            )}
                        </td>
                        <td>
                          {item.status === 0 ? (
                            <div className="pricing-operation">
                              <button
                                className="operation-button approve-button"
                                disabled={processingId === item.id}
                                onClick={() => approvePricing(item)}
                              >
                                <Check size={13} />
                                {processingId === item.id
                                  ? "处理中"
                                  : "采纳"}
                              </button>

                              <button
                                className="operation-button reject-button"
                                disabled={processingId === item.id}
                                onClick={() => rejectPricing(item)}
                              >
                                <X size={13} />
                                拒绝
                              </button>
                            </div>
                          ) : (
                            <span className="processed-text">
                              已处理
                            </span>
                          )}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={11} className="empty-cell">
                        暂无定价建议，请点击上方按钮生成。
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>门店</th>
                    <th>商品</th>
                    <th>当前库存</th>
                    <th>预测需求</th>
                    <th>安全库存</th>
                    <th>建议补货量</th>
                    <th>预计采购成本</th>
                    <th>预测周期</th>
                    <th>状态</th>
                    <th>操作</th>
                  </tr>
                </thead>

                <tbody>
                  {replenishment.length > 0 ? (
                    replenishment.map((item) => (
                      <tr key={item.id}>
                        <td>{item.store_name}</td>
                        <td className="product-name">
                          {item.product_name}
                        </td>
                        <td>
                          {formatNumber(item.current_stock)} 件
                        </td>
                        <td>
                          {formatNumber(item.predicted_demand)} 件
                        </td>
                        <td>
                          {formatNumber(item.safety_stock)} 件
                        </td>
                        <td className="decision-price">
                          {formatNumber(item.suggested_quantity)} 件
                        </td>
                        <td className="profit-text">
                          {formatMoney(item.suggested_purchase_cost)}
                        </td>
                        <td>{item.forecast_days} 天</td>
                        <td>
                          <StatusTag status={item.status} />
                        </td>
                        <td>
                          {item.status === 0 ? (
                            <div className="pricing-operation">
                              <button
                                className="operation-button approve-button"
                                disabled={processingId === item.id}
                                onClick={() =>
                                  approveReplenishment(item)
                                }
                              >
                                <Check size={13} />
                                {processingId === item.id
                                  ? "处理中"
                                  : "采纳"}
                              </button>

                              <button
                                className="operation-button reject-button"
                                disabled={processingId === item.id}
                                onClick={() =>
                                  rejectReplenishment(item)
                                }
                              >
                                <X size={13} />
                                拒绝
                              </button>
                            </div>
                          ) : (
                            <span className="processed-text">
                              已处理
                            </span>
                          )}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={10} className="empty-cell">
                        暂无补货计划，请点击上方按钮生成。
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="panel decision-algorithm-panel">
          <div className="panel-header">
            <div>
              <h3>算法决策说明</h3>
              <p>当前系统采用的核心业务决策逻辑</p>
            </div>
            <BrainCircuit size={20} className="panel-icon" />
          </div>

          <div className="decision-algorithm-grid">
            <div>
              <div className="algorithm-icon purple">
                <Tag size={19} />
              </div>
              <div>
                <strong>动态定价算法</strong>
                <p>
                  根据商品剩余库存、距离保质期和历史销售情况，
                  计算不同候选售价下的预计销量、收入和毛利，
                  选择综合收益较优的定价方案。
                </p>
                <small>Pricing Algorithm · pricing_v1.0</small>
              </div>
            </div>

            <div>
              <div className="algorithm-icon green">
                <ShoppingCart size={19} />
              </div>
              <div>
                <strong>智能补货算法</strong>
                <p>
                  根据近 30 天历史销量计算未来 7 天需求，
                  结合 3 天安全库存和当前有效库存，
                  得出门店商品的建议补货数量。
                </p>
                <small>
                  Replenishment Algorithm · replenishment_v1.0
                </small>
              </div>
            </div>
          </div>

          <div className="decision-algorithm-note">
            <AlertTriangle size={16} />
            当前算法输出的是辅助决策建议，实际定价和采购仍需由管理人员确认。
          </div>
        </section>

        <footer className="footer">
          <span>BakeMind AI © 2026</span>
          <span>烘焙连锁企业智能经营决策平台</span>
        </footer>
      </main>
    </div>
  );
}

function MetricCard({
  title,
  value,
  icon,
  color,
  description,
}: {
  title: string;
  value: string;
  icon: React.ReactNode;
  color: string;
  description: string;
}) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${color}`}>{icon}</div>
      <div className="metric-title">{title}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-description">{description}</div>
    </div>
  );
}