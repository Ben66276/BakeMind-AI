"use client";

import { useEffect, useState } from "react";
import ReactECharts from "echarts-for-react";
import {
  Package,
  TrendingUp,
  DollarSign,
  ShoppingBag,
  Search,
  RefreshCw,
} from "lucide-react";
import Sidebar from "@/components/Sidebar";

const API = "http://127.0.0.1:8000/api/v1/analytics/products";

const START_DATE = "2026-11-20";
const END_DATE = "2026-12-19";

interface Product {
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

const money = (v: number) =>
  new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 2,
  }).format(v || 0);

const number = (v: number) =>
  new Intl.NumberFormat("zh-CN").format(v || 0);

export default function ProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [keyword, setKeyword] = useState("");
  const [sortBy, setSortBy] = useState("sales_amount");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const res = await fetch(
        `${API}?start_date=${START_DATE}&end_date=${END_DATE}`,
        { cache: "no-store" }
      );

      if (!res.ok) {
        throw new Error("商品数据获取失败");
      }

      const data = await res.json();

      setProducts(Array.isArray(data) ? data : data.value || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "数据加载失败");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const filteredProducts = products
    .filter((p) => p.product_name.includes(keyword))
    .sort(
      (a, b) =>
        (b[sortBy as keyof Product] as number) -
        (a[sortBy as keyof Product] as number)
    );

  const totalSales = products.reduce(
    (sum, p) => sum + p.sales_amount,
    0
  );

  const totalProfit = products.reduce(
    (sum, p) => sum + p.gross_profit,
    0
  );

  const totalQuantity = products.reduce(
    (sum, p) => sum + p.sales_quantity,
    0
  );

  const averageMargin =
    totalSales > 0 ? (totalProfit / totalSales) * 100 : 0;

  const topProducts = products
    .slice()
    .sort((a, b) => b.sales_amount - a.sales_amount)
    .slice(0, 10);

  const chartOption = {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
    },
    legend: {
      bottom: 0,
      textStyle: { color: "#9299aa" },
    },
    grid: {
      left: 20,
      right: 25,
      top: 25,
      bottom: 65,
      containLabel: true,
    },
    xAxis: {
      type: "category",
      data: topProducts.map((p) => p.product_name),
      axisLabel: {
        color: "#9299aa",
        rotate: 25,
        interval: 0,
      },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: "#9299aa" },
      splitLine: { lineStyle: { color: "#edf0f5" } },
    },
    series: [
      {
        name: "销售额",
        type: "bar",
        data: topProducts.map((p) => p.sales_amount),
        barWidth: 25,
        itemStyle: {
          color: "#6658e8",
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
            <div className="breadcrumb">
              经营管理 / 商品经营分析
            </div>
            <h1>商品经营分析</h1>
          </div>

          <div className="topbar-actions">
            <div className="date-label">
              {START_DATE} 至 {END_DATE}
            </div>

            <button
              className="refresh-button"
              onClick={loadData}
              disabled={loading}
            >
              <RefreshCw size={16} />
              刷新数据
            </button>
          </div>
        </header>

        <section className="welcome-row">
          <div>
            <h2>商品经营表现</h2>
            <p>分析商品销售情况、盈利能力和经营贡献。</p>
          </div>
        </section>

        {error && (
          <div className="error-box">
            {error}
            <button onClick={loadData}>重新加载</button>
          </div>
        )}

        {loading && (
          <div className="loading-box">
            <RefreshCw className="spinning" size={20} />
            正在加载商品数据...
          </div>
        )}

        <section className="metric-grid">
          <Metric
            title="在售商品数量"
            value={`${products.length} 种`}
            icon={<Package size={20} />}
            color="purple"
          />

          <Metric
            title="商品销售总额"
            value={money(totalSales)}
            icon={<DollarSign size={20} />}
            color="blue"
          />

          <Metric
            title="商品销售毛利"
            value={money(totalProfit)}
            icon={<TrendingUp size={20} />}
            color="green"
          />

          <Metric
            title="商品加权毛利率"
            value={`${averageMargin.toFixed(2)}%`}
            icon={<ShoppingBag size={20} />}
            color="orange"
          />
        </section>

        <section className="panel product-panel">
          <div className="panel-header">
            <div>
              <h3>商品销售额 TOP 10</h3>
              <p>按照商品累计销售额排序</p>
            </div>
          </div>

          <ReactECharts
            option={chartOption}
            style={{ height: 330 }}
            notMerge
          />
        </section>

        <section className="panel product-panel">
          <div className="panel-header">
            <div>
              <h3>商品经营明细</h3>
              <p>共 {products.length} 种商品</p>
            </div>
          </div>

          <div className="filter-bar">
            <div className="search-box">
              <Search size={16} />
              <input
                placeholder="搜索商品名称..."
                value={keyword}
                onChange={(e) => setKeyword(e.target.value)}
              />
            </div>

            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
            >
              <option value="sales_amount">按销售额排序</option>
              <option value="sales_quantity">按销量排序</option>
              <option value="gross_profit">按毛利排序</option>
              <option value="gross_margin">按毛利率排序</option>
            </select>
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>排名</th>
                  <th>商品名称</th>
                  <th>销售单价</th>
                  <th>销量</th>
                  <th>销售额</th>
                  <th>销售成本</th>
                  <th>销售毛利</th>
                  <th>毛利率</th>
                </tr>
              </thead>

              <tbody>
                {filteredProducts.map((p, index) => (
                  <tr key={p.product_id}>
                    <td>{index + 1}</td>
                    <td className="product-name">{p.product_name}</td>
                    <td>{money(p.sale_price)}</td>
                    <td>{number(p.sales_quantity)}</td>
                    <td>{money(p.sales_amount)}</td>
                    <td>{money(p.sales_cost)}</td>
                    <td className="profit-text">
                      {money(p.gross_profit)}
                    </td>
                    <td>
                      <span className="margin-tag">
                        {p.gross_margin}%
                      </span>
                    </td>
                  </tr>
                ))}

                {filteredProducts.length === 0 && (
                  <tr>
                    <td colSpan={8} style={{ textAlign: "center" }}>
                      暂无符合条件的商品
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="table-footer">
            当前展示 {filteredProducts.length} 条商品数据
            <span>累计销售 {number(totalQuantity)} 件</span>
          </div>
        </section>

        <footer className="footer">
          <span>BakeMind AI © 2026</span>
          <span>商品经营分析模块</span>
        </footer>
      </main>
    </div>
  );
}

function Metric({
  title,
  value,
  icon,
  color,
}: {
  title: string;
  value: string;
  icon: React.ReactNode;
  color: string;
}) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${color}`}>{icon}</div>
      <div className="metric-title">{title}</div>
      <div className="metric-value">{value}</div>
    </div>
  );
}