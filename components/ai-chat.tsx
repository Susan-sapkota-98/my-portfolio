"use client";

import { FormEvent, useEffect, useRef, useState } from "react";

type Source = {
  file: string;
  section: string;
};

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
};

type ChatResponse = {
  answer: string;
  sources: Source[];
};

const API_URL =
  process.env.NEXT_PUBLIC_SUSAN_AI_API_URL ||
  "http://127.0.0.1:8000";

const suggestedQuestions = [
  "What are Susan's technical skills?",
  "Tell me about his AI projects.",
  "What is his educational background?",
];

export default function SusanAIChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const userQuestion = question.trim();

    if (!userQuestion || loading) return;

    setQuestion("");
    setMessages((current) => [
      ...current,
      { role: "user", content: userQuestion },
    ]);

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: userQuestion,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Something went wrong."
        );
      }

      const result: ChatResponse = data;

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: result.answer,
          sources: result.sources,
        },
      ]);
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Unable to connect to Susan AI.";

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: `Sorry, I couldn't process your question. ${message}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function askSuggestedQuestion(value: string) {
    setQuestion(value);
  }

  return (
    <main className="min-h-screen bg-white px-4 py-10 text-gray-900">
      <div className="mx-auto flex min-h-[85vh] max-w-3xl flex-col overflow-hidden rounded-2xl border border-gray-200 shadow-sm">

        <header className="border-b border-gray-200 px-6 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gray-900 text-xl text-white">
              <span>AI</span>
            </div>

            <div>
              <h1 className="text-lg font-semibold">
                Susan AI
              </h1>

              <p className="text-sm text-gray-500">
                Personal Portfolio Assistant
              </p>
            </div>

            <span className="ml-auto flex items-center gap-2 text-xs text-green-600">
              <span className="h-2 w-2 rounded-full bg-green-500" />
              AI Assistant
            </span>
          </div>
        </header>

        <section className="flex-1 space-y-5 overflow-y-auto p-6">

          {messages.length === 0 && (
            <div className="flex min-h-[45vh] flex-col items-center justify-center text-center">
              <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-gray-900 text-2xl font-semibold text-white">
                AI
              </div>

              <h2 className="text-2xl font-semibold">
                Welcome to Susan AI
              </h2>

              <p className="mt-3 max-w-md text-sm leading-6 text-gray-500">
                I can answer questions about Susan's
                education, technical skills, projects,
                experience, and research interests.
              </p>

              <div className="mt-8 w-full max-w-md space-y-2">
                <p className="mb-3 text-left text-xs font-semibold uppercase tracking-wider text-gray-400">
                  Try asking
                </p>

                {suggestedQuestions.map((item) => (
                  <button
                    key={item}
                    type="button"
                    onClick={() => askSuggestedQuestion(item)}
                    className="w-full rounded-xl border border-gray-200 px-4 py-3 text-left text-sm transition hover:border-gray-400 hover:bg-gray-50"
                  >
                    {item}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`flex ${
                message.role === "user"
                  ? "justify-end"
                  : "justify-start"
              }`}
            >
              <div className="max-w-[90%]">

                <div
                  className={`whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-7 ${
                    message.role === "user"
                      ? "bg-gray-900 text-white"
                      : "bg-gray-100 text-gray-800"
                  }`}
                >
                  {message.content}
                </div>

                {message.role === "assistant" &&
                  message.sources &&
                  message.sources.length > 0 && (
                    <div className="mt-3 space-y-2">
                      <p className="text-xs font-semibold uppercase tracking-wide text-gray-400">
                        Sources
                      </p>

                      <div className="flex flex-wrap gap-2">
                        {message.sources.map((source, i) => (
                          <span
                            key={`${source.file}-${source.section}-${i}`}
                            className="rounded-lg border border-gray-200 px-3 py-1.5 text-xs text-gray-600"
                          >
                            {source.file} · {source.section}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex justify-start">
              <div className="rounded-xl bg-gray-100 px-4 py-3 text-sm text-gray-500">
                Susan AI is thinking...
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />

        </section>

        <form
          onSubmit={handleSubmit}
          className="border-t border-gray-200 p-4"
        >
          <div className="flex items-center gap-3 rounded-xl border border-gray-300 px-4 py-2 focus-within:border-gray-900">
            <input
              type="text"
              value={question}
              onChange={(event) =>
                setQuestion(event.target.value)
              }
              placeholder="Ask something about Susan..."
              maxLength={1000}
              disabled={loading}
              className="min-w-0 flex-1 bg-transparent py-2 text-sm outline-none placeholder:text-gray-400 disabled:opacity-50"
            />

            <button
              type="submit"
              disabled={!question.trim() || loading}
              className="rounded-lg bg-gray-900 px-4 py-2 text-sm text-white transition hover:bg-gray-700 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {loading ? "..." : "Send"}
            </button>
          </div>

          <p className="mt-3 text-center text-xs text-gray-400">
            Susan AI answers using information from his
            personal knowledge base.
          </p>
        </form>

      </div>
    </main>
  );
}