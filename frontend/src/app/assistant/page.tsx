
"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import {
  Package,
  Send,
  Sparkles,
  User,
  Trash2,
  TrendingUp,
  Store,
  Lightbulb,
  AlertTriangle,
  ArrowDown,
  LoaderCircle,
  Copy,
  Check,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import Sidebar from "@/components/Sidebar";

const API_BASE = "http://127.0.0.1:8000/api/v1/assistant";

const QUICK_QUESTIONS = [
  {
    icon: TrendingUp,
    title: "经营情况分析",
    desc: "了解企业近期经营表现",
    question: "帮我分析近期整体经营情况",
  },
  {
    icon: Store,
    title: "门店销售对比",
    desc: "比较不同门店的销售表现",
    question: "最近哪家门店销售额最高？",
  },
  {
    icon: Package,
    title: "库存风险分析",
    desc: "发现库存积压和缺货风险",
    question: "当前库存有哪些风险？",
  },
  {
    icon: Lightbulb,
    title: "经营改善建议",
    desc: "获取数据驱动的经营建议",
    question: "根据近期经营数据给出改善建议",
  },
];

interface Message {
  id: number;
  role: "user" | "assistant";
  content: string;
  time: string;
}

export default function AssistantPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 1,
      role: "assistant",
      content:
        "你好！我是 **BakeMind AI**，你的智能经营顾问。\n\n我可以结合企业经营数据，帮助你分析销售表现、商品利润、库存风险，并提供智能定价与补货建议。\n\n你可以直接输入问题，也可以选择下方的快捷问题开始分析。",
      time: "刚刚",
    },
  ]);

  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showScrollButton, setShowScrollButton] = useState(false);
  const [copiedMessageId, setCopiedMessageId] = useState<number | null>(
    null
  );

  const messageAreaRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const copyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const shouldAutoScroll = useRef(true);

  const isInitial = messages.length <= 1;

  function getCurrentTime() {
    return new Date().toLocaleTimeString("zh-CN", {
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  // 滚动到最新消息
  const scrollToBottom = useCallback(
    (behavior: ScrollBehavior = "auto") => {
      const element = messageAreaRef.current;

      if (!element) return;

      element.scrollTo({
        top: element.scrollHeight,
        behavior,
      });
    },
    []
  );

  // 只有用户原本在底部时，才自动跟随新消息
  useEffect(() => {
    if (!shouldAutoScroll.current) return;

    const frame = requestAnimationFrame(() => {
      scrollToBottom("auto");
    });

    return () => cancelAnimationFrame(frame);
  }, [messages, loading, scrollToBottom]);

  // 监听消息区域滚动
  function handleScroll() {
    const element = messageAreaRef.current;

    if (!element) return;

    const distance =
      element.scrollHeight -
      element.scrollTop -
      element.clientHeight;

    const isNearBottom = distance < 120;

    shouldAutoScroll.current = isNearBottom;
    setShowScrollButton(!isNearBottom);
  }

  // 回到最新消息
  function handleScrollButton() {
    shouldAutoScroll.current = true;
    setShowScrollButton(false);
    scrollToBottom("smooth");
  }

  // 复制 AI 回答
  async function copyMessage(message: Message) {
    if (!message.content || loading) return;

    try {
      await navigator.clipboard.writeText(message.content);

      setCopiedMessageId(message.id);

      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
      }

      copyTimerRef.current = setTimeout(() => {
        setCopiedMessageId(null);
      }, 2000);
    } catch (err) {
      console.error("复制失败：", err);
      setError("复制失败，请检查浏览器剪贴板权限。");
    }
  }

  // 清理复制状态定时器
  useEffect(() => {
    return () => {
      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  // 输入框自适应高度
  function handleInputChange(
    e: React.ChangeEvent<HTMLTextAreaElement>
  ) {
    setInput(e.target.value);

    const textarea = e.target;

    textarea.style.height = "auto";
    textarea.style.height =
      Math.min(textarea.scrollHeight, 140) + "px";
  }

  // 发送消息
  async function sendMessage(question?: string) {
    const content = (question ?? input).trim();

    if (!content || loading) return;

    shouldAutoScroll.current = true;
    setShowScrollButton(false);

    const userMessage: Message = {
      id: Date.now(),
      role: "user",
      content,
      time: getCurrentTime(),
    };

    const assistantId = Date.now() + 1;

    const assistantMessage: Message = {
      id: assistantId,
      role: "assistant",
      content: "",
      time: getCurrentTime(),
    };

    setMessages((prev) => [
      ...prev,
      userMessage,
      assistantMessage,
    ]);

    setInput("");
    setLoading(true);
    setError("");

    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }

    try {
      const response = await fetch(`${API_BASE}/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: content,
        }),
      });

      if (!response.ok) {
        const errorText = await response.text();

        throw new Error(
          errorText || "请求失败，请稍后重试"
        );
      }

      if (!response.body) {
        throw new Error("浏览器不支持读取流式响应");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");

      while (true) {
        const { done, value } = await reader.read();

        if (done) break;

        const chunk = decoder.decode(value, {
          stream: true,
        });

        if (chunk) {
          setMessages((prev) =>
            prev.map((message) =>
              message.id === assistantId
                ? {
                    ...message,
                    content: message.content + chunk,
                  }
                : message
            )
          );
        }
      }

      const remaining = decoder.decode();

      if (remaining) {
        setMessages((prev) =>
          prev.map((message) =>
            message.id === assistantId
              ? {
                  ...message,
                  content: message.content + remaining,
                }
              : message
          )
        );
      }
    } catch (err) {
      const errorMessage =
        err instanceof Error
          ? err.message
          : "网络连接失败";

      setError(errorMessage);

      setMessages((prev) =>
        prev.map((message) =>
          message.id === assistantId
            ? {
                ...message,
                content:
                  message.content ||
                  "抱歉，本次请求失败，请检查后端服务后重试。",
              }
            : message
        )
      );
    } finally {
      setLoading(false);
    }
  }

  // 清空对话
  function clearMessages() {
    if (loading) return;

    shouldAutoScroll.current = true;

    setMessages([
      {
        id: Date.now(),
        role: "assistant",
        content:
          "对话已清空。有什么经营问题需要我帮你分析？",
        time: getCurrentTime(),
      },
    ]);

    setError("");
    setInput("");
    setShowScrollButton(false);
    setCopiedMessageId(null);

    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  }

  // Markdown 自定义渲染
  const markdownComponents = {
    table: ({ children }: any) => (
      <div className="markdown-table-wrapper">
        <table>{children}</table>
      </div>
    ),

    strong: ({ children }: any) => (
      <strong className="markdown-strong">{children}</strong>
    ),

    a: ({ children, href }: any) => (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="markdown-link"
      >
        {children}
      </a>
    ),

    h1: ({ children }: any) => (
      <h1 className="markdown-h1">{children}</h1>
    ),

    h2: ({ children }: any) => (
      <h2 className="markdown-h2">{children}</h2>
    ),

    h3: ({ children }: any) => (
      <h3 className="markdown-h3">{children}</h3>
    ),
  };

  return (
    <div className="dashboard assistant-dashboard">
      <Sidebar />

      <main className="main-content assistant-main">

        {/* 顶部导航 */}
        <header className="topbar assistant-topbar">
          <div>
            <div className="breadcrumb">
              智能决策 / AI 经营助手
            </div>
            <h1>AI 经营助手</h1>
          </div>

          <div className="topbar-actions">
            <div className="date-label assistant-ai-label">
              <Sparkles size={15} />
              智能经营分析
            </div>

            <button
              className="refresh-button assistant-clear-button"
              onClick={clearMessages}
              disabled={loading}
            >
              <Trash2 size={15} />
              清空对话
            </button>
          </div>
        </header>

        {/* 欢迎区域 */}
        <section className="welcome-row assistant-welcome">
          <div>
            <h2>智能经营顾问 👋</h2>
            <p>
              基于企业经营数据，为烘焙连锁门店提供智能分析与决策支持。
            </p>
          </div>

          <div className="data-source">
            <span className="status-dot" />
            AI 服务已就绪
          </div>
        </section>

        {/* 错误提示 */}
        {error && (
          <div className="error-box assistant-error">
            <AlertTriangle size={17} />
            <span>{error}</span>
            <button onClick={() => setError("")}>
              关闭
            </button>
          </div>
        )}

        {/* 能力卡片 */}
        {isInitial && (
          <section className="assistant-capability-grid">
            {[
              {
                icon: TrendingUp,
                title: "经营数据分析",
                desc: "销售额、毛利率、门店经营表现",
                color: "purple",
              },
              {
                icon: Package,
                title: "库存风险识别",
                desc: "库存积压、临期商品、缺货风险",
                color: "green",
              },
              {
                icon: Lightbulb,
                title: "智能决策解释",
                desc: "补货建议、定价建议与经营改善",
                color: "orange",
              },
            ].map((item) => (
              <div
                className="metric-card assistant-capability-card"
                key={item.title}
              >
                <div className={`metric-icon ${item.color}`}>
                  <item.icon size={19} />
                </div>

                <div className="metric-title">
                  {item.title}
                </div>

                <div className="assistant-capability-desc">
                  {item.desc}
                </div>
              </div>
            ))}
          </section>
        )}

        {/* 聊天主区域 */}
        <section className="panel assistant-chat-panel">

          {/* 对话顶部 */}
          <div className="assistant-chat-header">
            <div className="assistant-title-group">
              <div className="assistant-avatar">
                <Sparkles size={20} />
              </div>

              <div>
                <h3>BakeMind AI</h3>
                <p>企业经营数据智能分析助手</p>
              </div>
            </div>

            <div className="assistant-online">
              <span className="status-dot" />
              在线服务
            </div>
          </div>

          {/* 消息列表 */}
          <div
            className="assistant-message-area"
            ref={messageAreaRef}
            onScroll={handleScroll}
          >
            <div className="assistant-message-inner">

              {messages.map((message, index) => (
                <div
                  key={message.id}
                  className={`assistant-message-row ${
                    message.role === "user"
                      ? "assistant-message-user"
                      : "assistant-message-bot"
                  }`}
                >
                  {message.role === "assistant" && (
                    <div className="assistant-message-avatar assistant-bot-avatar">
                      <Sparkles size={17} />
                    </div>
                  )}

                  <div className="assistant-message-content">

                    {message.role === "user" ? (
                      <div className="assistant-user-bubble">
                        {message.content}
                      </div>
                    ) : (
                      <div className="assistant-bot-content">

                        {message.content && (
                          <div className="assistant-answer-toolbar">
                            <span className="assistant-answer-label">
                              <Sparkles size={13} />
                              BakeMind AI
                            </span>

                            {!(loading && index === messages.length - 1) && (
                              <button
                                className="assistant-copy-button"
                                onClick={() => copyMessage(message)}
                                title="复制回答"
                                aria-label="复制回答"
                              >
                                {copiedMessageId === message.id ? (
                                  <>
                                    <Check size={14} />
                                    <span>已复制</span>
                                  </>
                                ) : (
                                  <>
                                    <Copy size={14} />
                                    <span>复制</span>
                                  </>
                                )}
                              </button>
                            )}
                          </div>
                        )}

                        {message.content ? (
                          <div className="markdown-content">
                            <ReactMarkdown
                              remarkPlugins={[remarkGfm]}
                              components={markdownComponents}
                            >
                              {message.content}
                            </ReactMarkdown>
                          </div>
                        ) : loading &&
                          index === messages.length - 1 ? (
                          <div className="assistant-thinking">
                            <span className="thinking-dot" />
                            <span className="thinking-dot" />
                            <span className="thinking-dot" />
                            <span className="thinking-text">
                              正在分析经营数据...
                            </span>
                          </div>
                        ) : null}

                        {loading &&
                          index === messages.length - 1 &&
                          message.content && (
                            <span className="streaming-cursor" />
                          )}
                      </div>
                    )}

                    <span
                      className={`assistant-message-time ${
                        message.role === "user"
                          ? "assistant-user-time"
                          : ""
                      }`}
                    >
                      {message.time}
                    </span>
                  </div>

                  {message.role === "user" && (
                    <div className="assistant-message-avatar assistant-user-avatar">
                      <User size={17} />
                    </div>
                  )}
                </div>
              ))}

            </div>
          </div>

          {/* 回到底部 */}
          {showScrollButton && (
            <button
              className="assistant-scroll-bottom"
              onClick={handleScrollButton}
              aria-label="回到最新消息"
            >
              <ArrowDown size={17} />
            </button>
          )}

          {/* 快捷提问 */}
          {isInitial && (
            <div className="assistant-quick-area">
              <div className="assistant-section-label">
                <Sparkles size={14} />
                试试这样提问
              </div>

              <div className="assistant-quick-list">
                {QUICK_QUESTIONS.map((item) => (
                  <button
                    key={item.title}
                    onClick={() => sendMessage(item.question)}
                    disabled={loading}
                    className="assistant-quick-button"
                  >
                    <span className="quick-icon">
                      <item.icon size={17} />
                    </span>

                    <span className="quick-text">
                      <strong>{item.title}</strong>
                      <small>{item.desc}</small>
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* 输入区域 */}
          <div className="assistant-input-area">
            <div className="assistant-input-box">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={handleInputChange}
                onKeyDown={(e) => {
                  if (
                    e.key === "Enter" &&
                    !e.shiftKey &&
                    !e.nativeEvent.isComposing
                  ) {
                    e.preventDefault();
                    sendMessage();
                  }
                }}
                placeholder="向 BakeMind AI 提问，例如：最近哪家门店销售额最高？"
                rows={1}
                className="assistant-textarea"
                disabled={loading}
              />

              <button
                onClick={() => sendMessage()}
                disabled={!input.trim() || loading}
                className="assistant-send-button"
                aria-label="发送消息"
              >
                {loading ? (
                  <LoaderCircle
                    size={19}
                    className="send-loading"
                  />
                ) : (
                  <Send size={18} />
                )}
              </button>
            </div>

            <div className="assistant-input-footer">
              <span>
                <Sparkles size={12} />
                BakeMind AI
              </span>

              <span>
                Enter 发送 · Shift + Enter 换行
              </span>
            </div>

            <p className="assistant-disclaimer">
              AI 分析结果仅供经营决策参考，具体业务操作需人工确认
            </p>
          </div>

        </section>

        <footer className="footer assistant-footer">
          <span>BakeMind AI © 2026</span>
          <span>烘焙连锁企业智能经营决策平台</span>
        </footer>

      </main>

      <style jsx>{`

        /* 页面基础 */

        .assistant-dashboard {
          min-height: 100vh;
        }

        .assistant-main {
          min-width: 0;
        }

        .assistant-topbar {
          margin-bottom: 20px;
        }

        .assistant-ai-label {
          gap: 7px;
        }

        .assistant-clear-button {
          transition: all 0.2s ease;
        }

        .assistant-clear-button:disabled {
          opacity: 0.45;
          cursor: not-allowed;
        }

        .assistant-welcome {
          margin-bottom: 20px;
        }

        /* 能力卡片 */

        .assistant-capability-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 18px;
          margin-bottom: 22px;
        }

        .assistant-capability-card {
          min-height: 125px;
          padding: 20px;
          border: 1px solid #edf0f5;
          transition: all 0.2s ease;
        }

        .assistant-capability-card:hover {
          transform: translateY(-3px);
          box-shadow: 0 8px 24px rgba(42, 48, 75, 0.06);
        }

        .assistant-capability-desc {
          margin-top: 9px;
          color: #9299aa;
          font-size: 12px;
          line-height: 1.7;
        }

        /* 聊天面板 */

        .assistant-chat-panel {
          position: relative;
          display: flex;
          flex-direction: column;
          height: 760px;
          max-height: calc(100vh - 300px);
          min-height: 620px;
          min-width: 0;
          overflow: hidden;
          box-sizing: border-box;
          padding: 0;
          border: 1px solid #e9ebf2;
          border-radius: 16px;
          background: #ffffff;
          box-shadow: 0 4px 20px rgba(35, 42, 70, 0.035);
        }

        /* 顶部 */

        .assistant-chat-header {
          min-height: 76px;
          flex-shrink: 0;
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 16px 32px;
          border-bottom: 1px solid #edf0f5;
          background: #ffffff;
        }

        .assistant-title-group {
          display: flex;
          align-items: center;
          gap: 13px;
        }

        .assistant-avatar {
          width: 42px;
          height: 42px;
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 13px;
          color: #6658e8;
          background: linear-gradient(135deg, #f0edff, #e9e5ff);
        }

        .assistant-title-group h3 {
          margin: 0;
          color: #303749;
          font-size: 15px;
          font-weight: 700;
        }

        .assistant-title-group p {
          margin: 5px 0 0;
          color: #9299aa;
          font-size: 12px;
        }

        .assistant-online {
          display: flex;
          align-items: center;
          gap: 8px;
          color: #18a77d;
          font-size: 12px;
        }

        .assistant-online .status-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: #18b98b;
          box-shadow: 0 0 0 3px rgba(24, 185, 139, 0.1);
        }

        /* 消息滚动区域 */

        .assistant-message-area {
          position: relative;
          flex: 1 1 0;
          min-height: 0;
          height: 0;
          width: 100%;
          min-width: 0;
          overflow-y: auto;
          overflow-x: hidden;
          padding: 38px 34px 48px;
          box-sizing: border-box;
          background: #ffffff;
          scroll-behavior: auto;
          overscroll-behavior: contain;
          -webkit-overflow-scrolling: touch;
        }

        .assistant-message-area::-webkit-scrollbar {
          width: 7px;
        }

        .assistant-message-area::-webkit-scrollbar-track {
          background: transparent;
        }

        .assistant-message-area::-webkit-scrollbar-thumb {
          border-radius: 10px;
          background: #e1e4ec;
        }

        .assistant-message-area::-webkit-scrollbar-thumb:hover {
          background: #c9cedb;
        }

        .assistant-message-inner {
          width: 100%;
          max-width: 850px;
          margin: 0 auto;
        }

        /* 消息行 */

        .assistant-message-row {
          display: flex;
          align-items: flex-start;
          gap: 15px;
          margin-bottom: 38px;
          animation: messageFadeIn 0.25s ease;
        }

        @keyframes messageFadeIn {
          from {
            opacity: 0;
            transform: translateY(7px);
          }

          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        /* 头像 */

        .assistant-message-avatar {
          width: 34px;
          height: 34px;
          flex-shrink: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 50%;
        }

        .assistant-bot-avatar {
          margin-top: 2px;
          color: #6658e8;
          background: #f0edff;
        }

        .assistant-user-avatar {
          color: white;
          background: #626b7e;
        }

        /* 消息内容 */

        .assistant-message-content {
          display: flex;
          flex-direction: column;
          align-items: flex-start;
          min-width: 0;
          max-width: calc(100% - 49px);
          flex: 1;
        }

        .assistant-message-user {
          justify-content: flex-end;
          align-items: flex-start;
        }

        .assistant-message-user .assistant-message-content {
          align-items: flex-end;
          flex: 0 1 auto;
          max-width: 76%;
        }

        /* 用户气泡 */

        .assistant-user-bubble {
          padding: 13px 19px;
          color: #ffffff;
          background: #7164e8;
          border-radius: 18px 5px 18px 18px;
          font-size: 15px;
          line-height: 1.8;
          white-space: pre-wrap;
          overflow-wrap: anywhere;
          box-shadow: 0 3px 10px rgba(102, 88, 232, 0.12);
        }

        /* AI 回答 */

        .assistant-bot-content {
          position: relative;
          width: 100%;
          min-width: 0;
          color: #374151;
          font-size: 15px;
          line-height: 1.9;
          overflow-wrap: anywhere;
        }

        /* 回答工具栏 */

        .assistant-answer-toolbar {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          min-height: 30px;
          margin-bottom: 8px;
        }

        .assistant-answer-label {
          display: flex;
          align-items: center;
          gap: 6px;
          color: #8b83cf;
          font-size: 12px;
          font-weight: 600;
        }

        .assistant-copy-button {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 5px;
          padding: 5px 10px;
          border: 1px solid #e9eaf2;
          border-radius: 7px;
          color: #858ca0;
          background: #ffffff;
          font-size: 11px;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .assistant-copy-button:hover {
          border-color: #d4cff8;
          color: #6658e8;
          background: #f8f7ff;
        }

        .assistant-message-time {
          margin-top: 9px;
          padding: 0 3px;
          color: #a4a9b5;
          font-size: 11px;
        }

        .assistant-user-time {
          text-align: right;
        }

        /* Markdown */

        .markdown-content {
          width: 100%;
          color: #374151;
          font-size: 15px;
          line-height: 1.9;
          overflow-wrap: anywhere;
          word-break: normal;
        }

        .markdown-content p {
          margin: 13px 0;
        }

        .markdown-content p:first-child {
          margin-top: 0;
        }

        .markdown-content p:last-child {
          margin-bottom: 0;
        }

        .markdown-content strong {
          color: #252d3d;
          font-weight: 700;
        }

        .markdown-content .markdown-strong {
          color: #39318c;
          font-weight: 700;
        }

        /* 标题 */

        .markdown-content .markdown-h1,
        .markdown-content .markdown-h2,
        .markdown-content .markdown-h3,
        .markdown-content h4 {
          color: #252d3d;
          font-weight: 700;
          line-height: 1.55;
        }

        .markdown-content .markdown-h1 {
          margin: 30px 0 18px;
          padding-bottom: 13px;
          border-bottom: 1px solid #e9eaf2;
          font-size: 23px;
          letter-spacing: -0.5px;
        }

        .markdown-content .markdown-h2 {
          margin: 30px 0 15px;
          padding: 2px 0 2px 13px;
          border-left: 4px solid #7568e8;
          font-size: 19px;
          letter-spacing: -0.2px;
        }

        .markdown-content .markdown-h3 {
          margin: 23px 0 11px;
          font-size: 16px;
          color: #403a83;
        }

        .markdown-content h4 {
          margin: 18px 0 9px;
          font-size: 15px;
        }

        /* 列表 */

        .markdown-content ul,
        .markdown-content ol {
          padding-left: 27px;
          margin: 14px 0;
        }

        .markdown-content li {
          padding-left: 4px;
          margin: 8px 0;
        }

        .markdown-content li::marker {
          color: #8276e9;
          font-weight: 700;
        }

        .markdown-content li > p {
          margin: 4px 0;
        }

        /* 引用 */

        .markdown-content blockquote {
          margin: 18px 0;
          padding: 14px 18px;
          border-left: 4px solid #887ce9;
          border-radius: 0 9px 9px 0;
          background: #f7f6ff;
          color: #5f6680;
        }

        .markdown-content blockquote p {
          margin: 5px 0;
        }

        /* 表格 */

        .markdown-table-wrapper {
          width: 100%;
          margin: 20px 0;
          overflow-x: auto;
          border: 1px solid #e7e9f0;
          border-radius: 10px;
        }

        .markdown-content table {
          width: 100%;
          min-width: 480px;
          border-collapse: collapse;
          font-size: 13px;
          line-height: 1.7;
        }

        .markdown-content th,
        .markdown-content td {
          padding: 13px 15px;
          border-right: 1px solid #edf0f5;
          border-bottom: 1px solid #edf0f5;
          text-align: left;
          white-space: nowrap;
        }

        .markdown-content th:last-child,
        .markdown-content td:last-child {
          border-right: none;
        }

        .markdown-content tr:last-child td {
          border-bottom: none;
        }

        .markdown-content th {
          color: #343b4c;
          background: #f5f6fa;
          font-weight: 700;
        }

        .markdown-content td {
          color: #50596c;
          background: #ffffff;
        }

        .markdown-content tr:hover td {
          background: #faf9ff;
        }

        /* 代码 */

        .markdown-content code {
          padding: 3px 6px;
          border-radius: 5px;
          color: #6658d9;
          background: #f2f0ff;
          font-size: 0.88em;
          font-family: Consolas, monospace;
        }

        .markdown-content pre {
          max-width: 100%;
          overflow-x: auto;
          margin: 18px 0;
          padding: 17px;
          border: 1px solid #e9ebf2;
          border-radius: 10px;
          background: #f7f8fb;
          line-height: 1.7;
        }

        .markdown-content pre code {
          padding: 0;
          color: #41495a;
          background: transparent;
          white-space: pre;
        }

        .markdown-content hr {
          margin: 25px 0;
          border: none;
          border-top: 1px solid #edf0f5;
        }

        .markdown-link {
          color: #6658d9;
          text-decoration: underline;
          text-underline-offset: 3px;
        }

        /* 思考动画 */

        .assistant-thinking {
          display: flex;
          align-items: center;
          gap: 6px;
          padding: 10px 0;
          color: #858ca0;
          font-size: 13px;
        }

        .thinking-dot {
          width: 6px;
          height: 6px;
          border-radius: 50%;
          background: #8b7ff0;
          animation: thinkingPulse 1.2s infinite ease-in-out;
        }

        .thinking-dot:nth-child(2) {
          animation-delay: 0.15s;
        }

        .thinking-dot:nth-child(3) {
          animation-delay: 0.3s;
        }

        .thinking-text {
          margin-left: 5px;
        }

        @keyframes thinkingPulse {
          0%, 80%, 100% {
            opacity: 0.35;
            transform: scale(0.75);
          }

          40% {
            opacity: 1;
            transform: scale(1);
          }
        }

        .streaming-cursor {
          display: inline-block;
          width: 6px;
          height: 16px;
          margin-left: 3px;
          vertical-align: middle;
          border-radius: 2px;
          background: #796bf0;
          animation: cursorBlink 0.9s infinite;
        }

        @keyframes cursorBlink {
          0%, 50% {
            opacity: 1;
          }

          51%, 100% {
            opacity: 0;
          }
        }

        /* 回到底部 */

        .assistant-scroll-bottom {
          position: absolute;
          right: 35px;
          bottom: 150px;
          z-index: 5;
          width: 40px;
          height: 40px;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 1px solid #e7e8f0;
          border-radius: 50%;
          color: #6658e8;
          background: white;
          box-shadow: 0 3px 12px rgba(30, 35, 60, 0.1);
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .assistant-scroll-bottom:hover {
          transform: translateY(-2px);
          background: #f7f5ff;
        }

        /* 快捷提问 */

        .assistant-quick-area {
          flex-shrink: 0;
          padding: 18px 30px 20px;
          border-top: 1px solid #edf0f5;
          background: #ffffff;
        }

        .assistant-section-label {
          display: flex;
          align-items: center;
          gap: 7px;
          margin-bottom: 13px;
          color: #858ca0;
          font-size: 12px;
          font-weight: 600;
        }

        .assistant-section-label svg {
          color: #8276e9;
        }

        .assistant-quick-list {
          display: grid;
          grid-template-columns: repeat(4, minmax(0, 1fr));
          gap: 10px;
        }

        .assistant-quick-button {
          display: flex;
          align-items: center;
          gap: 10px;
          min-width: 0;
          padding: 12px 11px;
          border: 1px solid #eceef4;
          border-radius: 10px;
          color: #525b6d;
          background: #ffffff;
          text-align: left;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .assistant-quick-button:hover:not(:disabled) {
          transform: translateY(-2px);
          border-color: #d3cdfd;
          background: #faf9ff;
          box-shadow: 0 4px 12px rgba(102, 88, 232, 0.06);
        }

        .assistant-quick-button:disabled {
          opacity: 0.45;
          cursor: not-allowed;
        }

        .quick-icon {
          width: 34px;
          height: 34px;
          flex-shrink: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 9px;
          color: #7164df;
          background: #f2f0ff;
        }

        .quick-text {
          display: flex;
          flex-direction: column;
          gap: 4px;
          min-width: 0;
        }

        .quick-text strong {
          color: #424a5c;
          font-size: 12px;
          font-weight: 650;
          white-space: nowrap;
        }

        .quick-text small {
          color: #a0a6b4;
          font-size: 10px;
          line-height: 1.4;
          white-space: nowrap;
        }

        /* 输入区域 */

        .assistant-input-area {
          flex-shrink: 0;
          padding: 19px 30px 17px;
          border-top: 1px solid #edf0f5;
          background: #ffffff;
        }

        .assistant-input-box {
          display: flex;
          align-items: flex-end;
          gap: 12px;
          max-width: 850px;
          margin: 0 auto;
          padding: 10px 11px 10px 19px;
          border: 1px solid #e4e6ee;
          border-radius: 16px;
          background: #f9fafc;
          transition: all 0.2s ease;
        }

        .assistant-input-box:focus-within {
          border-color: #a89ff0;
          background: #ffffff;
          box-shadow: 0 0 0 3px rgba(102, 88, 232, 0.07);
        }

        .assistant-textarea {
          flex: 1;
          min-width: 0;
          min-height: 42px;
          max-height: 140px;
          resize: none;
          padding: 10px 3px;
          color: #41495a;
          background: transparent;
          border: none;
          outline: none;
          font-size: 14px;
          line-height: 1.7;
          font-family: inherit;
        }

        .assistant-textarea::placeholder {
          color: #a0a6b4;
        }

        .assistant-textarea:disabled {
          opacity: 0.65;
        }

        .assistant-send-button {
          width: 42px;
          height: 42px;
          flex-shrink: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          color: #ffffff;
          background: #6658e8;
          border: none;
          border-radius: 12px;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .assistant-send-button:hover:not(:disabled) {
          transform: translateY(-1px);
          background: #5546d5;
          box-shadow: 0 4px 12px rgba(102, 88, 232, 0.2);
        }

        .assistant-send-button:disabled {
          opacity: 0.4;
          cursor: not-allowed;
        }

        .send-loading {
          animation: sendRotate 1s linear infinite;
        }

        @keyframes sendRotate {
          to {
            transform: rotate(360deg);
          }
        }

        .assistant-input-footer {
          display: flex;
          justify-content: space-between;
          max-width: 850px;
          margin: 10px auto 0;
          color: #a2a8b5;
          font-size: 10px;
        }

        .assistant-input-footer span {
          display: flex;
          align-items: center;
          gap: 5px;
        }

        .assistant-input-footer svg {
          color: #8b7ff0;
        }

        .assistant-disclaimer {
          margin: 11px 0 0;
          color: #a7acb8;
          text-align: center;
          font-size: 10px;
        }

        /* 错误提示 */

        .assistant-error {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 18px;
        }

        .assistant-error span {
          flex: 1;
        }

        /* 页面底部 */

        .assistant-footer {
          margin-top: 20px;
        }

        /* 平板 */

        @media (max-width: 1100px) {
          .assistant-quick-list {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }
        }

        @media (max-width: 900px) {
          .assistant-capability-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }

          .assistant-message-area {
            padding: 28px 22px 38px;
          }

          .assistant-chat-header {
            padding-left: 22px;
            padding-right: 22px;
          }

          .assistant-input-area {
            padding-left: 22px;
            padding-right: 22px;
          }
        }

        /* 手机 */

        @media (max-width: 600px) {
          .assistant-capability-grid {
            grid-template-columns: 1fr;
          }

          .assistant-chat-panel {
            height: 680px;
            max-height: calc(100dvh - 220px);
            min-height: 560px;
            border-radius: 12px;
          }

          .assistant-chat-header {
            padding: 14px;
          }

          .assistant-message-area {
            flex: 1 1 0;
            min-height: 0;
            height: 0;
            padding: 22px 14px 30px;
            overflow-y: auto;
          }

          .assistant-message-content {
            max-width: calc(100% - 43px);
          }

          .assistant-message-user .assistant-message-content {
            max-width: 82%;
          }

          .assistant-message-row {
            gap: 9px;
            margin-bottom: 28px;
          }

          .assistant-message-avatar {
            width: 31px;
            height: 31px;
          }

          .assistant-bot-content,
          .markdown-content {
            font-size: 14px;
          }

          .markdown-content .markdown-h1 {
            font-size: 20px;
          }

          .markdown-content .markdown-h2 {
            font-size: 17px;
          }

          .assistant-user-bubble {
            padding: 11px 14px;
            font-size: 13px;
          }

          .assistant-quick-area {
            padding: 15px;
          }

          .assistant-quick-list {
            grid-template-columns: 1fr 1fr;
            gap: 8px;
          }

          .assistant-quick-button {
            padding: 10px 8px;
            gap: 7px;
          }

          .quick-icon {
            width: 29px;
            height: 29px;
          }

          .quick-text strong {
            font-size: 11px;
          }

          .quick-text small {
            display: none;
          }

          .assistant-input-area {
            padding: 14px 13px;
          }

          .assistant-input-footer {
            font-size: 9px;
          }

          .assistant-scroll-bottom {
            right: 16px;
            bottom: 175px;
          }

          .assistant-online {
            font-size: 10px;
          }

          .assistant-title-group h3 {
            font-size: 14px;
          }

          .assistant-title-group p {
            font-size: 11px;
          }
        }

      `}</style>
    </div>
  );
}
