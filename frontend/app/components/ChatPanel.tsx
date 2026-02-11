"use client";

import { useState, useRef, useEffect } from "react";
import {
  Send,
  Bot,
  User,
  Loader2,
  ThumbsUp,
  ThumbsDown,
  AlertTriangle,
  Wrench,
  FileText,
  ChevronDown,
  ChevronUp,
  Sparkles,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import { API, ChatMessage, ChatResponse, Citation } from "../config/api";

interface ChatPanelProps {
  selectedEmployee: string;
  onNewMessage?: () => void;
}

const SUGGESTED_QUESTIONS = [
  "How many sick days can I carry over to next year?",
  "What is the difference between PPO and HDHP plans?",
  "What is the per diem rate for domestic travel?",
  "How many days of casual leave am I entitled to?",
  "What are the core collaboration hours for remote work?",
  "What is my current leave balance?",
  "What benefits am I enrolled in?",
  "When is the open enrollment period?",
];

export default function ChatPanel({ selectedEmployee, onNewMessage }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [expandedCitations, setExpandedCitations] = useState<Record<number, boolean>>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (messageText?: string) => {
    const text = messageText || input.trim();
    if (!text || isLoading) return;

    const userMessage: ChatMessage = { role: "user", content: text };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const res = await fetch(API.chat, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          session_id: sessionId,
          employee_id: selectedEmployee,
        }),
      });

      if (!res.ok) throw new Error("Failed to get response");

      const data: ChatResponse = await res.json();
      setSessionId(data.session_id);

      const assistantMessage: ChatMessage = {
        role: "assistant",
        content: data.answer,
        citations: data.citations,
        category: data.category,
        tool_used: data.tool_used,
        tool_result: data.tool_result,
        escalated: data.escalated,
        processing_time: data.processing_time,
        timestamp: data.timestamp,
      };

      setMessages((prev) => [...prev, assistantMessage]);
      onNewMessage?.();
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "Sorry, I encountered an error connecting to the server. Please make sure the backend is running on port 8000.",
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFeedback = async (messageIndex: number, rating: "positive" | "negative") => {
    if (!sessionId) return;
    try {
      await fetch(API.chatFeedback, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: sessionId,
          message_index: messageIndex,
          rating,
        }),
      });
    } catch {
      // silently fail
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const toggleCitation = (msgIndex: number) => {
    setExpandedCitations((prev) => ({ ...prev, [msgIndex]: !prev[msgIndex] }));
  };

  const renderCitations = (citations: Citation[], msgIndex: number) => {
    if (!citations || citations.length === 0) return null;
    const isExpanded = expandedCitations[msgIndex];

    return (
      <div className="mt-3">
        <button
          onClick={() => toggleCitation(msgIndex)}
          className="flex items-center gap-1.5 text-xs text-indigo-400 hover:text-indigo-300 transition-colors"
        >
          <FileText size={12} />
          <span>{citations.length} source{citations.length > 1 ? "s" : ""}</span>
          {isExpanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        </button>

        {isExpanded && (
          <div className="mt-2 space-y-2 animate-fade-in">
            {citations.map((c) => (
              <div
                key={c.id}
                className="bg-slate-800/50 border border-slate-700/50 rounded-lg p-3 text-xs"
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="font-semibold text-indigo-300">[{c.id}] {c.source}</span>
                  <span className="text-slate-500">
                    {c.page ? `Page ${c.page}` : ""} | Relevance: {(c.relevance * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="text-slate-400 font-medium mb-1">{c.section}</div>
                <div className="text-slate-500 leading-relaxed">{c.text}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="flex flex-col h-full">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center mb-4 animate-pulse-glow">
              <Sparkles size={28} className="text-white" />
            </div>
            <h2 className="text-xl font-bold text-white mb-2">Smart HR Policy Assistant</h2>
            <p className="text-slate-400 text-sm max-w-md mb-6">
              Ask me anything about company policies, leave balances, benefits, travel reimbursement, and more. I&apos;ll find the answer from our policy documents and HRIS system.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-w-lg w-full">
              {SUGGESTED_QUESTIONS.slice(0, 6).map((q, i) => (
                <button
                  key={i}
                  onClick={() => handleSend(q)}
                  className="text-left text-xs bg-slate-800/60 hover:bg-slate-700/60 border border-slate-700/50 hover:border-indigo-500/50 rounded-lg p-3 text-slate-300 hover:text-white transition-all duration-200"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, i) => (
            <div
              key={i}
              className={`flex gap-3 animate-slide-up ${
                msg.role === "user" ? "justify-end" : "justify-start"
              }`}
              style={{ animationDelay: `${i * 0.05}s` }}
            >
              {msg.role === "assistant" && (
                <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center mt-1">
                  <Bot size={16} className="text-white" />
                </div>
              )}

              <div
                className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                  msg.role === "user"
                    ? "bg-indigo-600 text-white rounded-br-md"
                    : "bg-slate-800/80 border border-slate-700/50 text-slate-200 rounded-bl-md"
                }`}
              >
                {msg.escalated && (
                  <div className="flex items-center gap-2 text-amber-400 text-xs font-semibold mb-2 bg-amber-400/10 rounded-lg px-2 py-1">
                    <AlertTriangle size={14} />
                    <span>Escalated to HR</span>
                  </div>
                )}

                {msg.tool_used && !msg.escalated && (
                  <div className="flex items-center gap-2 text-emerald-400 text-xs font-semibold mb-2 bg-emerald-400/10 rounded-lg px-2 py-1">
                    <Wrench size={14} />
                    <span>HRIS Tool: {msg.tool_used.replace(/_/g, " ")}</span>
                  </div>
                )}

                <div className={msg.role === "assistant" ? "chat-markdown text-sm" : "text-sm"}>
                  {msg.role === "assistant" ? (
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  ) : (
                    msg.content
                  )}
                </div>

                {msg.role === "assistant" && msg.citations && renderCitations(msg.citations, i)}

                {msg.role === "assistant" && (
                  <div className="flex items-center justify-between mt-3 pt-2 border-t border-slate-700/30">
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleFeedback(i, "positive")}
                        className="p-1 rounded hover:bg-slate-700/50 text-slate-500 hover:text-emerald-400 transition-colors"
                        title="Helpful"
                      >
                        <ThumbsUp size={13} />
                      </button>
                      <button
                        onClick={() => handleFeedback(i, "negative")}
                        className="p-1 rounded hover:bg-slate-700/50 text-slate-500 hover:text-red-400 transition-colors"
                        title="Not helpful"
                      >
                        <ThumbsDown size={13} />
                      </button>
                    </div>
                    {msg.processing_time !== undefined && (
                      <span className="text-[10px] text-slate-600">
                        {msg.processing_time}s
                        {msg.category && ` · ${msg.category}`}
                      </span>
                    )}
                  </div>
                )}
              </div>

              {msg.role === "user" && (
                <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-slate-700 flex items-center justify-center mt-1">
                  <User size={16} className="text-slate-300" />
                </div>
              )}
            </div>
          ))
        )}

        {isLoading && (
          <div className="flex gap-3 justify-start animate-fade-in">
            <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
              <Bot size={16} className="text-white" />
            </div>
            <div className="bg-slate-800/80 border border-slate-700/50 rounded-2xl rounded-bl-md px-4 py-3">
              <div className="flex items-center gap-1.5">
                <div className="typing-dot w-2 h-2 bg-indigo-400 rounded-full" />
                <div className="typing-dot w-2 h-2 bg-indigo-400 rounded-full" />
                <div className="typing-dot w-2 h-2 bg-indigo-400 rounded-full" />
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-slate-800 p-4">
        <div className="flex items-end gap-2">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about policies, leave, benefits, travel..."
              rows={1}
              className="w-full bg-slate-800/60 border border-slate-700/50 rounded-xl px-4 py-3 pr-12 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500/50 focus:ring-1 focus:ring-indigo-500/25 resize-none transition-all"
              style={{ minHeight: "44px", maxHeight: "120px" }}
            />
          </div>
          <button
            onClick={() => handleSend()}
            disabled={!input.trim() || isLoading}
            className="flex-shrink-0 w-11 h-11 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-700 disabled:text-slate-500 text-white flex items-center justify-center transition-all duration-200"
          >
            {isLoading ? (
              <Loader2 size={18} className="animate-spin" />
            ) : (
              <Send size={18} />
            )}
          </button>
        </div>
        <p className="text-[10px] text-slate-600 mt-2 text-center">
          Answers are generated from company policy documents. Always verify critical information with HR.
        </p>
      </div>
    </div>
  );
}
