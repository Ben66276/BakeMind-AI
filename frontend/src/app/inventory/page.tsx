"use client";

import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import {
  AlertTriangle,
  Package,
  Clock,
  DollarSign,
  RefreshCw,
  CheckCircle2,
  Warehouse,
  TrendingUp,
} from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api/v1/analytics";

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

export default function InventoryPage() {
  const [data, setData] = useState<InventoryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadData() {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(`${API_BASE}/inventory`);

      if (!response.ok) {
        throw new Error("库存数据请求失败");
      }

      const result = await response.json();
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "数据加载失败");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const expiredRate =
    data && data.inventory_quantity > 0
      ? (data.expired_quantity / data.inventory_quantity) * 100
      : 0;

  const expiringRate =
    data && data.inventory_quantity > 0
      ? (data.expiring_quantity / data.inventory_quantity) * 100
      : 0;

  return (
    <div className="dashboard">
      <Sidebar />

      <main className="main-content">
        <header className="topbar">
          <div>
            <div className="breadcrumb">
              经营管理 <span>/</span> 库存智能分析
            </div>
            <h1>库存智能分析</h1>
          </div>

          <div className="topbar-actions">
            <span className="date-label">Inventory Intelligence</span>

            <button
              className="refresh-button"
              onClick={loadData}
              disabled={loading}
            >
              <RefreshCw
                size={15}
                className={loading ? "spin-icon" : ""}
              />
              {loading ? "加载中..." : "刷新数据"}
            </button>
          </div>
        </header>

        <section className="welcome-row">
          <div>
            <h2>库存健康状况</h2>
            <p>
              监控库存规模、资金占用与临期过期风险，辅助企业优化库存管理。
            </p>
          </div>

          <div className="data-source">
            <span className="status-dot" />
            当前库存快照
          </div>
        </section>

        {loading && !data ? (
          <div className="panel loading-state">
            正在加载库存数据...
          </div>
        ) : error ? (
          <div className="error-box">
            <AlertTriangle size={18} />
            <span>{error}</span>
            <button onClick={loadData}>重新加载</button>
          </div>
        ) : data ? (
          <>
            {/* 核心库存指标 */}
            <section className="metric-grid">
              <div className="metric-card">
                <div className="metric-icon purple">
                  <Package size={21} />
                </div>
                <div className="metric-title">当前库存数量</div>
                <div className="metric-value">
                  {data.inventory_quantity.toLocaleString("zh-CN")}
                  <small> 件</small>
                </div>
                <div className="metric-note">
                  当前未售出的库存数量
                </div>
              </div>

              <div className="metric-card">
                <div className="metric-icon blue">
                  <DollarSign size={21} />
                </div>
                <div className="metric-title">库存价值</div>
                <div className="metric-value">
                  ¥
                  {data.inventory_value.toLocaleString("zh-CN", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}
                </div>
                <div className="metric-note">
                  当前库存资金占用
                </div>
              </div>

              <div className="metric-card">
                <div className="metric-icon green">
                  <Warehouse size={21} />
                </div>
                <div className="metric-title">库存批次</div>
                <div className="metric-value">
                  {data.batch_count}
                  <small> 批</small>
                </div>
                <div className="metric-note">
                  当前存在库存的批次
                </div>
              </div>

              <div className="metric-card">
                <div className="metric-icon orange">
                  <AlertTriangle size={21} />
                </div>
                <div className="metric-title">过期库存</div>
                <div className="metric-value danger-text">
                  {data.expired_quantity.toLocaleString("zh-CN")}
                  <small> 件</small>
                </div>
                <div className="metric-note">
                  占当前库存 {expiredRate.toFixed(2)}%
                </div>
              </div>
            </section>

            {/* 库存风险和损耗分析 */}
            <section className="content-grid">
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h3>库存风险分布</h3>
                    <p>根据商品有效期识别库存风险</p>
                  </div>
                  <AlertTriangle size={20} />
                </div>

                <div className="risk-list">
                  <div className="risk-item">
                    <div className="risk-info">
                      <span className="risk-dot expired" />
                      <span>过期库存</span>
                      <strong>{data.expired_quantity} 件</strong>
                    </div>

                    <div className="progress-track">
                      <div
                        className="progress-fill expired-fill"
                        style={{ width: `${Math.min(expiredRate, 100)}%` }}
                      />
                    </div>

                    <small>{expiredRate.toFixed(2)}%</small>
                  </div>

                  <div className="risk-item">
                    <div className="risk-info">
                      <span className="risk-dot expiring" />
                      <span>临期库存</span>
                      <strong>{data.expiring_quantity} 件</strong>
                    </div>

                    <div className="progress-track">
                      <div
                        className="progress-fill expiring-fill"
                        style={{ width: `${Math.min(expiringRate, 100)}%` }}
                      />
                    </div>

                    <small>{expiringRate.toFixed(2)}%</small>
                  </div>
                </div>

                <div className="risk-footnote">
                  <AlertTriangle size={14} />
                  风险比例以当前库存数量为计算基数。
                </div>
              </div>

              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h3>库存损耗情况</h3>
                    <p>统计已经登记的库存损耗记录</p>
                  </div>
                  <Clock size={20} />
                </div>

                <div className="wastage-summary">
                  <div>
                    <span>损耗记录数</span>
                    <strong>{data.wastage_count}</strong>
                  </div>

                  <div>
                    <span>损耗数量</span>
                    <strong>{data.wastage_quantity} 件</strong>
                  </div>

                  <div>
                    <span>损耗金额</span>
                    <strong>
                      ¥{data.wastage_amount.toFixed(2)}
                    </strong>
                  </div>
                </div>

                <div className="risk-footnote">
                  <Clock size={14} />
                  损耗数据以系统中已登记的记录为准。
                </div>
              </div>
            </section>

            {/* 库存风险预警 */}
            <section className="panel alert-panel">
              <div className="panel-header">
                <div>
                  <h3>库存风险预警</h3>
                  <p>系统根据当前库存数据生成的风险提示</p>
                </div>
                <AlertTriangle size={21} />
              </div>

              {data.expired_quantity > 0 ? (
                <div className="alert-item danger-alert">
                  <AlertTriangle size={20} />
                  <div>
                    <strong>发现过期库存，需要优先处理</strong>
                    <p>
                      当前有 {data.expired_quantity} 件库存被判定为过期。
                      应暂停相关批次销售，核查批次有效期，并按照企业流程处理。
                    </p>
                  </div>
                </div>
              ) : (
                <div className="alert-item success-alert">
                  <CheckCircle2 size={20} />
                  <div>
                    <strong>暂未发现过期库存</strong>
                    <p>
                      当前库存数据中没有被判定为过期的商品。
                    </p>
                  </div>
                </div>
              )}

              {data.expiring_quantity > 0 ? (
                <div className="alert-item warning-alert">
                  <Clock size={20} />
                  <div>
                    <strong>存在临期库存</strong>
                    <p>
                      当前有 {data.expiring_quantity} 件商品即将到期，
                      建议结合剩余保质期、历史销量和门店需求制定处理方案。
                    </p>
                  </div>
                </div>
              ) : (
                <div className="alert-item success-alert">
                  <CheckCircle2 size={20} />
                  <div>
                    <strong>暂未发现临期库存</strong>
                    <p>
                      当前库存数据中没有被判定为临期的商品。
                    </p>
                  </div>
                </div>
              )}
            </section>

            {/* 经营管理建议 */}
            <section className="panel">
              <div className="panel-header">
                <div>
                  <h3>经营管理建议</h3>
                  <p>基于当前库存指标的管理建议</p>
                </div>
                <TrendingUp size={20} />
              </div>

              <div className="store-summary">
                <div>
                  <strong>01 · 过期库存核查</strong>
                  <p>
                    优先核查过期批次，确认实际库存状态，避免过期商品继续销售。
                  </p>
                </div>

                <div>
                  <strong>02 · 临期商品处理</strong>
                  <p>
                    结合商品销量和剩余保质期，评估折价促销或门店调拨的可行性。
                  </p>
                </div>

                <div>
                  <strong>03 · 优化库存结构</strong>
                  <p>
                    分析商品周转速度，减少滞销和过量生产，降低库存损耗。
                  </p>
                </div>
              </div>
            </section>
          </>
        ) : null}

        <footer className="footer">
          BakeMind AI © 2026 · 库存智能分析
        </footer>
      </main>

      <style jsx>{`
        .spin-icon {
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          from {
            transform: rotate(0deg);
          }
          to {
            transform: rotate(360deg);
          }
        }

        :global(.main-content) {
          background: #f7f8fc;
        }

        :global(.welcome-row) {
          margin-bottom: 25px;
        }

        :global(.welcome-row h2) {
          font-size: 21px;
          font-weight: 700;
          color: #26243a;
          letter-spacing: -0.4px;
        }

        :global(.welcome-row p) {
          color: #858397;
          font-size: 13px;
          margin-top: 7px;
        }

        :global(.metric-grid) {
          gap: 18px;
          margin-bottom: 22px;
        }

        :global(.metric-card) {
          position: relative;
          overflow: hidden;
          padding: 23px;
          border: 1px solid #efeff5;
          border-radius: 16px;
          background: #ffffff;
          box-shadow: 0 3px 12px rgba(39, 35, 75, 0.025);
          transition: all 0.25s ease;
        }

        :global(.metric-card:hover) {
          transform: translateY(-4px);
          box-shadow: 0 10px 28px rgba(65, 55, 130, 0.09);
          border-color: #e3defd;
        }

        :global(.metric-icon) {
          width: 43px;
          height: 43px;
          border-radius: 13px;
          display: flex;
          align-items: center;
          justify-content: center;
          margin-bottom: 17px;
        }

        :global(.metric-icon.purple) {
          color: #6958df;
          background: #f0edff;
        }

        :global(.metric-icon.blue) {
          color: #4389dc;
          background: #eaf3ff;
        }

        :global(.metric-icon.green) {
          color: #2eaa79;
          background: #e8f8f0;
        }

        :global(.metric-icon.orange) {
          color: #e69a42;
          background: #fff3e5;
        }

        :global(.metric-title) {
          color: #858397;
          font-size: 13px;
          margin-bottom: 9px;
        }

        :global(.metric-value) {
          color: #25243a;
          font-size: 27px;
          font-weight: 750;
          letter-spacing: -0.8px;
        }

        :global(.metric-value small) {
          font-size: 13px;
          font-weight: 500;
          color: #9291a3;
        }

        :global(.metric-note) {
          color: #a09fb0;
          font-size: 12px;
          margin-top: 12px;
        }

        .danger-text {
          color: #e45b62 !important;
        }

        :global(.content-grid) {
          gap: 18px;
          margin-bottom: 20px;
        }

        :global(.panel) {
          padding: 23px;
          border: 1px solid #efeff5;
          border-radius: 16px;
          background: #ffffff;
          box-shadow: 0 3px 12px rgba(39, 35, 75, 0.025);
          margin-bottom: 20px;
        }

        :global(.panel-header) {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding-bottom: 17px;
          border-bottom: 1px solid #f1f0f6;
        }

        :global(.panel-header h3) {
          color: #29283d;
          font-size: 16px;
          font-weight: 700;
        }

        :global(.panel-header p) {
          color: #9998a9;
          font-size: 12px;
          margin-top: 6px;
        }

        :global(.panel-header > svg) {
          color: #8274e5;
          background: #f2efff;
          padding: 9px;
          width: 38px;
          height: 38px;
          border-radius: 11px;
        }

        .risk-list {
          display: flex;
          flex-direction: column;
          gap: 27px;
          margin-top: 25px;
        }

        .risk-item {
          display: flex;
          flex-direction: column;
          gap: 10px;
        }

        .risk-info {
          display: flex;
          align-items: center;
          gap: 9px;
          font-size: 13px;
          color: #69687b;
        }

        .risk-info strong {
          margin-left: auto;
          color: #29283a;
          font-size: 14px;
          font-weight: 700;
        }

        .risk-dot {
          width: 9px;
          height: 9px;
          border-radius: 50%;
          flex-shrink: 0;
        }

        .risk-dot.expired {
          background: #ed7378;
          box-shadow: 0 0 0 4px #fff0f0;
        }

        .risk-dot.expiring {
          background: #efa94e;
          box-shadow: 0 0 0 4px #fff5e7;
        }

        .progress-track {
          height: 10px;
          overflow: hidden;
          border-radius: 10px;
          background: #f1f0f6;
        }

        .progress-fill {
          height: 100%;
          border-radius: 10px;
          transition: width 0.6s ease;
        }

        .expired-fill {
          background: linear-gradient(90deg, #f18b8e, #e45b62);
        }

        .expiring-fill {
          background: linear-gradient(90deg, #f5c477, #e9a044);
        }

        .risk-item > small {
          color: #9291a3;
          font-size: 12px;
          text-align: right;
        }

        .risk-footnote {
          display: flex;
          align-items: center;
          gap: 7px;
          margin-top: 23px;
          padding-top: 15px;
          border-top: 1px solid #f0eff5;
          color: #9291a3;
          font-size: 12px;
        }

        .wastage-summary {
          display: flex;
          flex-direction: column;
          gap: 0;
          margin-top: 14px;
        }

        .wastage-summary > div {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 15px 2px;
          border-bottom: 1px solid #f3f2f7;
        }

        .wastage-summary > div:last-child {
          border-bottom: none;
        }

        .wastage-summary span {
          color: #858497;
          font-size: 13px;
        }

        .wastage-summary strong {
          color: #29283a;
          font-size: 19px;
          font-weight: 700;
        }

        .alert-panel {
          margin-bottom: 20px;
        }

        .alert-item {
          display: flex;
          align-items: flex-start;
          gap: 14px;
          margin-top: 14px;
          padding: 17px 19px;
          border-radius: 12px;
          transition: transform 0.2s ease;
        }

        .alert-item:hover {
          transform: translateX(3px);
        }

        .alert-item > svg {
          flex-shrink: 0;
          margin-top: 2px;
        }

        .alert-item strong {
          display: block;
          margin-bottom: 7px;
          font-size: 14px;
        }

        .alert-item p {
          margin: 0;
          font-size: 12px;
          line-height: 1.8;
          opacity: 0.85;
        }

        .danger-alert {
          color: #c94d55;
          background: linear-gradient(110deg, #fff0f0, #fff7f7);
          border: 1px solid #ffe4e4;
        }

        .warning-alert {
          color: #b87925;
          background: linear-gradient(110deg, #fff6e8, #fffbf4);
          border: 1px solid #ffedcf;
        }

        .success-alert {
          color: #278b63;
          background: linear-gradient(110deg, #edf9f3, #f6fcf8);
          border: 1px solid #dff3e8;
        }

        :global(.store-summary) {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 14px;
          margin-top: 20px;
        }

        :global(.store-summary > div) {
          padding: 18px;
          border: 1px solid #efedf8;
          border-radius: 12px;
          background: #faf9ff;
          transition: all 0.2s ease;
        }

        :global(.store-summary > div:hover) {
          background: #f3f0ff;
          border-color: #ded8ff;
          transform: translateY(-3px);
        }

        :global(.store-summary strong) {
          color: #5146a9;
          font-size: 13px;
          font-weight: 700;
        }

        :global(.store-summary p) {
          color: #858397;
          font-size: 12px;
          line-height: 1.8;
          margin-top: 10px;
        }

        .loading-state {
          padding: 55px 20px;
          text-align: center;
          color: #858497;
        }

        @media (max-width: 1100px) {
          :global(.store-summary) {
            grid-template-columns: 1fr;
          }
        }

        @media (max-width: 900px) {
          .wastage-summary {
            gap: 0;
          }
        }
      `}</style>
    </div>
  );
}