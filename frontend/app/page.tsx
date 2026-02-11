"use client";

import { useState } from "react";
import Sidebar from "./components/Sidebar";
import ChatPanel from "./components/ChatPanel";
import AnalyticsPanel from "./components/AnalyticsPanel";

type Tab = "chat" | "documents" | "analytics";

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>("chat");
  const [selectedEmployee, setSelectedEmployee] = useState("EMP001");

  return (
    <div className="flex h-screen bg-[#0a0a0a]">
      {/* Sidebar */}
      <Sidebar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        selectedEmployee={selectedEmployee}
        onEmployeeChange={setSelectedEmployee}
      />

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="h-14 border-b border-slate-800 flex items-center justify-between px-6 flex-shrink-0">
          <div>
            <h2 className="text-sm font-semibold text-white capitalize">
              {activeTab === "chat" && "Policy Chat"}
              {activeTab === "documents" && "Knowledge Base"}
              {activeTab === "analytics" && "Analytics Dashboard"}
            </h2>
            <p className="text-[10px] text-slate-500">
              {activeTab === "chat" && "Ask questions about company policies, leave, benefits, and more"}
              {activeTab === "documents" && "Manage uploaded policy documents and knowledge base"}
              {activeTab === "analytics" && "Monitor chatbot performance and usage metrics"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="flex items-center gap-1.5 text-[10px] text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 rounded-full px-2.5 py-1">
              <span className="w-1.5 h-1.5 bg-emerald-400 rounded-full animate-pulse" />
              Online
            </span>
          </div>
        </header>

        {/* Content Area */}
        <div className="flex-1 min-h-0">
          {activeTab === "chat" && (
            <ChatPanel selectedEmployee={selectedEmployee} />
          )}
          {activeTab === "documents" && (
            <DocumentsView />
          )}
          {activeTab === "analytics" && (
            <AnalyticsPanel />
          )}
        </div>
      </main>
    </div>
  );
}

function DocumentsView() {
  return (
    <div className="h-full flex items-center justify-center p-6">
      <div className="text-center max-w-md">
        <div className="w-16 h-16 rounded-2xl bg-slate-800/60 border border-slate-700/50 flex items-center justify-center mx-auto mb-4">
          <svg
            className="w-8 h-8 text-slate-500"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z"
            />
          </svg>
        </div>
        <h3 className="text-lg font-semibold text-white mb-2">Knowledge Base</h3>
        <p className="text-sm text-slate-400 mb-4">
          Your policy documents are managed from the sidebar. Use the <strong className="text-indigo-400">+</strong> button in the Knowledge Base section to upload new PDFs.
        </p>
        <div className="grid grid-cols-2 gap-3 text-left">
          {[
            { label: "Leave Policy", desc: "PTO, sick, parental, bereavement" },
            { label: "Benefits Guide", desc: "Health, dental, vision, FSA/HSA" },
            { label: "Travel Policy", desc: "Authorization, reimbursement, per diem" },
            { label: "Code of Conduct", desc: "Workplace behavior, remote work" },
            { label: "Onboarding Guide", desc: "First week, probation period" },
            { label: "Payroll Policy", desc: "Pay schedule, overtime rules" },
          ].map((item) => (
            <div
              key={item.label}
              className="bg-slate-800/30 border border-slate-700/30 rounded-lg p-3"
            >
              <p className="text-xs font-medium text-slate-300">{item.label}</p>
              <p className="text-[10px] text-slate-500 mt-0.5">{item.desc}</p>
            </div>
          ))}
        </div>
        <p className="text-[10px] text-slate-600 mt-4">
          6 sample policy documents pre-loaded for demonstration
        </p>
      </div>
    </div>
  );
}
