import React, { useState } from 'react';
import { Bot, Send } from 'lucide-react';
import { ErrorBanner, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { GlobalFilters } from '../types';

const SAMPLE_QUESTIONS = [
  'Why is profitability declining and where is discount margin leakage?',
  'Which categories should management investigate?',
  'Which customer segments contribute the most revenue?',
  'Which products are generating losses?',
  'Explain the statistical test results and forecasting outlook.',
];

export function AiAnalystPage({ filters }: { filters: GlobalFilters }) {
  const [question, setQuestion] = useState(SAMPLE_QUESTIONS[0]);
  const [response, setResponse] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const ask = async (q = question) => {
    if (!q.trim()) return;
    setLoading(true);
    setError(null);
    try {
      setResponse(await api.askAiAnalyst(q, filters));
    } catch (e: any) {
      setError(e.message || 'Failed to query AI analyst');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <SectionCard
        title="AI Business Analyst (Grounded Evidence Architecture)"
        subtitle="Uses validated aggregated metrics only (zero PII sent externally). Works with or without GEMINI_API_KEY."
      >
        <div className="flex flex-wrap gap-2 mb-4">
          {SAMPLE_QUESTIONS.map((q) => (
            <button
              key={q}
              onClick={() => {
                setQuestion(q);
                ask(q);
              }}
              className="rounded-full border border-slate-300 dark:border-slate-700 px-3 py-1 text-[11px] hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer text-left"
            >
              {q}
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask();
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask an analytical question about the active filtered dataset..."
            className="flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-3 py-2 text-xs"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white px-4 py-2 text-xs font-medium disabled:opacity-50 cursor-pointer"
          >
            <Send className="h-3.5 w-3.5" />
            {loading ? 'Analyzing...' : 'Ask Analyst'}
          </button>
        </form>
      </SectionCard>

      {error && <ErrorBanner message={error} />}

      {response && (
        <SectionCard
          title="Analyst Response"
          subtitle={`Mode: ${response.mode} · Engine: ${response.model}`}
          action={
            <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/15 text-sky-500 px-2.5 py-0.5 text-[11px] font-medium">
              <Bot className="h-3 w-3" />
              {response.gemini_configured ? 'Gemini Configured' : 'Deterministic Engine'}
            </span>
          }
        >
          {response.warning && (
            <div className="mb-3 rounded-lg bg-amber-500/10 border border-amber-500/30 p-2.5 text-xs text-amber-500">
              {response.warning}
            </div>
          )}
          <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-700 dark:text-slate-200">
            {response.answer}
          </pre>

          <details className="mt-4 rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs">
            <summary className="cursor-pointer font-medium text-slate-500">
              View Grounded Supporting Evidence (Aggregated JSON)
            </summary>
            <pre className="mt-2 max-h-64 overflow-auto text-[11px] font-mono text-slate-500">
              {JSON.stringify(response.supporting_evidence, null, 2)}
            </pre>
          </details>
        </SectionCard>
      )}
    </div>
  );
}
