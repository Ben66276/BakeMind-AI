"use client";

import { useEffect, useState } from "react";
import ReactECharts from "echarts-for-react";
import {
  Bell,
  RefreshCw,
  TrendingUp,
  ShoppingBag,
  Wallet,
  AlertTriangle,
  Store,
  CalendarDays,
  ChevronRight,
  CircleDollarSign,
} from "lucide-react";
import Sidebar from "@/components/Sidebar";

const API_BASE = "http://127.0.0.1:8000/api/v1/analytics";

const START_DATE = "2026-11-20";
const END_DATE = "2026-12-19";

interface Overview {
  start_date: string;
  end_date: string;
  order_count: number;
  sales_quantity: number;
  sales_amount: number;
  sales_cost: number;
  gross_profit: number;
  gross_margin: number;
}

interface StoreData {
  store_id: number;
  store_name: string;
  order_count: number;
  sales_quantity: number;
  sales_amount: number;
  sales_cost: number;
  gross_profit: number;
  gross_margin: number;
}

interface ProductData {
  product_id: number;
  product_name: string;
  sale_price: number;
  cost_price: number;
  sales_quantity: number;
  sales_amount: number;
  sales_cost: number;
  gross_profit: number;
  gross_margin: number;
}

interface InventoryData {
  batch_count: number;
  inventory_quantity: number;
  inventory_value: number;
  expiring_quantity: number;
  expired_quantity: number;
  wastage_count: number;
  wastage_quantity: number;
  wastage_amount: number;
}

function formatMoney(value: number) {
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 2,
  }).format(value || 0);
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("zh-CN").format(value || 0);
}

export default function Dashboard() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [stores, setStores] = useState<StoreData[]>([]);
  const [products, setProducts] = useState<ProductData[]>([]);
  const [inventory, setInventory] = useState<InventoryData | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const query = `start_date=${START_DATE}&end_date=${END_DATE}`;

      const [overviewRes, storesRes, productsRes, inventoryRes] =
        await Promise.all([
          fetch(`${API_BASE}/overview?${query}`, { cache: "no-store" }),
          fetch(`${API_BASE}/stores?${query}`, { cache: "no-store" }),
          fetch(`${API_BASE}/products?${query}`, { cache: "no-store" }),
          fetch(`${API_BASE}/inventory`, { cache: "no-store" }),
        ]);

      if (
        !overviewRes.ok ||
        !storesRes.ok ||
        !productsRes.ok ||
        !inventoryRes.ok
      ) {
        throw new Error("后端接口请求失败，请检查 FastAPI 服务。");
      }

      const overviewData = await overviewRes.json();
      const storesData = await storesRes.json();
      const productsData = await productsRes.json();
      const inventoryData = await inventoryRes.json();

      setOverview(overviewData);

      setStores(
        Array.isArray(storesData) ? storesData : storesData.value || []
      );

      setProducts(
        Array.isArray(productsData) ? productsData : productsData.value || []
      );

      setInventory(inventoryData);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "数据加载失败，请稍后重试。"
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const storeChartOption = {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      valueFormatter: (value: number) => formatMoney(value),
    },
    grid: {
      left: 15,
      right: 25,
      top: 25,
      bottom: 20,
      containLabel: true,
    },
    xAxis: {
      type: "value",
      axisLabel: {
        color: "#9299aa",
        formatter: (value: number) => `${Math.round(value / 10000)}万`,
      },
      splitLine: {
        lineStyle: { color: "#edf0f5" },
      },
    },
    yAxis: {
      type: "category",
      data: stores.map((item) => item.store_name),
      axisLabel: { color: "#555d70" },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    series: [
      {
        type: "bar",
        data: stores.map((item) => item.sales_amount),
        barWidth: 22,
        itemStyle: {
          color: "#6658e8",
          borderRadius: [0, 6, 6, 0],
        },
        label: {
          show: true,
          position: "right",
          color: "#555d70",
          formatter: (params: { value: number }) =>
            `${(params.value / 10000).toFixed(2)}万`,
        },
      },
    ],
  };

  const productChartOption = {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
    },
    grid: {
      left: 10,
      right: 20,
      top: 15,
      bottom: 35,
      containLabel: true,
    },
    xAxis: {
      type: "category",
      data: products.slice(0, 8).map((item) => item.product_name),
      axisLabel: {
        color: "#9299aa",
        rotate: 25,
        interval: 0,
      },
      axisLine: { lineStyle: { color: "#e8eaf0" } },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: "#9299aa" },
      splitLine: { lineStyle: { color: "#edf0f5" } },
    },
    series: [
      {
        type: "bar",
        data: products.slice(0, 8).map((item) => item.sales_quantity),
        barWidth: 24,
        itemStyle: {
          color: "#18b98b",
          borderRadius: [5, 5, 0, 0],
        },
      },
    ],
  };

  return (
    <div className="dashboard">
      <Sidebar />

      <main className="main-content">
        <header className="topbar">
          <div>
            <div className="breadcrumb">经营管理 / 经营驾驶舱</div>
            <h1>经营驾驶舱</h1>
          </div>

          <div className="topbar-actions">
            <div className="date-label">
              <CalendarDays size={16} />
              {START_DATE} 至 {END_DATE}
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
            <h2>企业经营总览 👋</h2>
            <p>实时掌握企业经营状况，辅助管理决策。</p>
          </div>

          <div className="data-source">
            <span className="status-dot" />
            数据来源：MySQL 业务数据库
          </div>
        </section>

        {error && (
          <div className="error-box">
            <AlertTriangle size={18} />
            {error}
            <button onClick={loadData}>重新加载</button>
          </div>
        )}

        {loading && (
          <div className="loading-box">
            <RefreshCw className="spinning" size={20} />
            正在加载经营数据...
          </div>
        )}

        <section className="metric-grid">
          <MetricCard
            title="销售总额"
            value={overview ? formatMoney(overview.sales_amount) : "--"}
            icon={<Wallet size={20} />}
            color="purple"
            description="统计周期内累计销售收入"
          />

          <MetricCard
            title="销售毛利"
            value={overview ? formatMoney(overview.gross_profit) : "--"}
            icon={<CircleDollarSign size={20} />}
            color="green"
            description="销售额减去销售成本"
          />

          <MetricCard
            title="销售毛利率"
            value={overview ? `${overview.gross_margin}%` : "--"}
            icon={<TrendingUp size={20} />}
            color="orange"
            description="毛利占销售额的比例"
          />

          <MetricCard
            title="销售订单"
            value={overview ? formatNumber(overview.order_count) : "--"}
            icon={<ShoppingBag size={20} />}
            color="blue"
            description={`累计销售 ${formatNumber(
              overview?.sales_quantity || 0
            )} 件`}
          />
        </section>

        <section className="content-grid">
          <div className="panel store-panel">
            <div className="panel-header">
              <div>
                <h3>门店销售对比</h3>
                <p>各门店累计销售额</p>
              </div>
              <Store size={20} className="panel-icon" />
            </div>

            {stores.length > 0 ? (
              <ReactECharts
                option={storeChartOption}
                style={{ height: 260 }}
                notMerge
              />
            ) : (
              <EmptyData />
            )}

            <div className="store-summary">
              {stores.map((store) => (
                <div className="store-summary-item" key={store.store_id}>
                  <div>
                    <span className="store-dot" />
                    {store.store_name}
                  </div>
                  <strong>{formatMoney(store.sales_amount)}</strong>
                </div>
              ))}
            </div>
          </div>

          <div className="panel inventory-panel">
            <div className="panel-header">
              <div>
                <h3>库存风险预警</h3>
                <p>当前库存批次风险概况</p>
              </div>
              <AlertTriangle
                size={20}
                className="panel-icon warning-icon"
              />
            </div>

            <div className="inventory-total">
              <span>当前剩余库存</span>
              <strong>
                {inventory
                  ? formatNumber(inventory.inventory_quantity)
                  : "--"}
                <small> 件</small>
              </strong>
              <span className="inventory-value">
                库存价值：
                {inventory ? formatMoney(inventory.inventory_value) : "--"}
              </span>
            </div>

            <div className="risk-item">
              <div className="risk-info">
                <span className="risk-color red" />
                <span>过期库存</span>
              </div>
              <strong>
                {inventory
                  ? formatNumber(inventory.expired_quantity)
                  : "--"}{" "}
                件
              </strong>
            </div>

            <div className="risk-item">
              <div className="risk-info">
                <span className="risk-color orange" />
                <span>临期库存</span>
              </div>
              <strong>
                {inventory
                  ? formatNumber(inventory.expiring_quantity)
                  : "--"}{" "}
                件
              </strong>
            </div>

            <div className="risk-item">
              <div className="risk-info">
                <span className="risk-color green" />
                <span>库存批次</span>
              </div>
              <strong>
                {inventory ? formatNumber(inventory.batch_count) : "--"} 批
              </strong>
            </div>

            <div className="risk-note">
              <AlertTriangle size={16} />
              过期库存应优先核查并及时处理，避免继续销售。
            </div>
          </div>
        </section>

        <section className="panel product-panel">
          <div className="panel-header">
            <div>
              <h3>商品销售排行</h3>
              <p>按销售额排序，展示商品经营表现</p>
            </div>

            <div className="panel-more">
              查看全部 <ChevronRight size={15} />
            </div>
          </div>

          {products.length > 0 ? (
            <>
              <div className="product-chart">
                <ReactECharts
                  option={productChartOption}
                  style={{ height: 270 }}
                  notMerge
                />
              </div>

              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>排名</th>
                      <th>商品名称</th>
                      <th>销售数量</th>
                      <th>销售额</th>
                      <th>销售毛利</th>
                      <th>毛利率</th>
                    </tr>
                  </thead>

                  <tbody>
                    {products.slice(0, 8).map((product, index) => (
                      <tr key={product.product_id}>
                        <td>
                          <span className={`rank rank-${index + 1}`}>
                            {index + 1}
                          </span>
                        </td>
                        <td className="product-name">
                          {product.product_name}
                        </td>
                        <td>{formatNumber(product.sales_quantity)}</td>
                        <td>{formatMoney(product.sales_amount)}</td>
                        <td className="profit-text">
                          {formatMoney(product.gross_profit)}
                        </td>
                        <td>
                          <span className="margin-tag">
                            {product.gross_margin}%
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <EmptyData />
          )}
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

function EmptyData() {
  return <div className="empty-data">暂无可展示的数据</div>;
}