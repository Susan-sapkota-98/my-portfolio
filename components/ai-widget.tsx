
"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import {
  MessageCircle,
  X,
  Send,
  Sparkles,
  LoaderCircle,
  Trash2,
} from "lucide-react";

import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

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

const STORAGE_KEY = "susan-ai-chat-history";

const suggestedQuestions = [
  "Who is Susan Sapkota?",
  "What are his technical skills?",
  "Tell me about his AI projects.",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isSource(value: unknown): value is Source {
  return (
    isRecord(value) &&
    typeof value.file === "string" &&
    typeof value.section === "string"
  );
}

function isChatMessage(value: unknown): value is ChatMessage {
  if (!isRecord(value)) return false;

  return (
    (value.role === "user" || value.role === "assistant") &&
    typeof value.content === "string" &&
    (
      value.sources === undefined ||
      (
        Array.isArray(value.sources) &&
        value.sources.every(isSource)
      )
    )
  );
}

export default function SusanAIWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [historyLoaded, setHistoryLoaded] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load previous conversation from localStorage
  useEffect(() => {
    try {
      const savedMessages = localStorage.getItem(STORAGE_KEY);

      if (savedMessages) {
        const parsedMessages: unknown = JSON.parse(savedMessages);

        if (Array.isArray(parsedMessages)) {
          const validMessages = parsedMessages.filter(isChatMessage);
          setMessages(validMessages);
        }
      }
    } catch {
      localStorage.removeItem(STORAGE_KEY);
    } finally {
      setHistoryLoaded(true);
    }
  }, []);

  // Save conversation whenever messages change
  useEffect(() => {
    if (!historyLoaded) return;

    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(messages)
      );
    } catch (error) {
      console.error("Unable to save chat history:", error);
    }
  }, [messages, historyLoaded]);

  // Automatically scroll to the latest message
  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({
        behavior: "smooth",
      });
    }
  }, [messages, loading, isOpen]);

  // Close chatbot using Escape key
  useEffect(() => {
    function handleEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    }

    window.addEventListener("keydown", handleEscape);

    return () => {
      window.removeEventListener("keydown", handleEscape);
    };
  }, []);

  // Send a message to the FastAPI backend
  async function sendMessage(value: string) {
    const userQuestion = value.trim();

    if (!userQuestion || loading || !historyLoaded) return;

    setQuestion("");

    setMessages((current) => [
      ...current,
      {
        role: "user",
        content: userQuestion,
      },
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
          history: messages.slice(-6).map(({ role, content }) => ({
            role,
            content,
          })),
        }),
      });

      const data: ChatResponse & { detail?: string } =
        await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to process your question."
        );
      }

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: data.answer,
          sources: data.sources || [],
        },
      ]);
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "Unable to connect to Susan AI.";

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: `Sorry, something went wrong. ${errorMessage}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  // Handle chat form submission
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendMessage(question);
  }

  // Clear the current conversation
  function clearConversation() {
    if (loading) return;

    setMessages([]);
    setQuestion("");
  }

  return (
    <div className="fixed bottom-6 right-6 z-[100] flex flex-col items-end gap-3">

      {/* Chat Window */}
      {isOpen && (
        <div
          role="dialog"
          aria-modal="false"
          aria-labelledby="susan-ai-title"
          className="flex h-[min(620px,calc(100dvh-110px))] w-[calc(100vw-32px)] flex-col overflow-hidden rounded-2xl border border-white/10 bg-[#09090b] text-white shadow-[0_20px_80px_rgba(0,0,0,0.6)] sm:w-[390px]"
        >

          {/* Header */}
          <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">

            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-black">
                <Sparkles size={21} />
              </div>

              <div>
                <h2
                  id="susan-ai-title"
                  className="font-semibold tracking-wide"
                >
                  Susan AI
                </h2>

                <div className="flex items-center gap-2 text-xs text-gray-400">
                  <span className="h-2 w-2 rounded-full bg-green-500" />
                  Personal AI Assistant
                </div>
              </div>
            </div>

            {/* Clear and Close Buttons */}
            <div className="flex items-center gap-1">

              <button
                type="button"
                onClick={clearConversation}
                disabled={messages.length === 0 || loading}
                aria-label="Clear conversation"
                title="Clear conversation"
                className="rounded-lg p-2 text-gray-400 transition hover:bg-white/10 hover:text-white disabled:cursor-not-allowed disabled:opacity-30"
              >
                <Trash2 size={18} />
              </button>

              <button
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label="Close Susan AI"
                className="rounded-lg p-2 text-gray-400 transition hover:bg-white/10 hover:text-white"
              >
                <X size={20} />
              </button>

            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 space-y-5 overflow-y-auto p-4">

            {messages.length === 0 && (
              <div className="flex min-h-full flex-col items-center justify-center text-center">

                <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-white/10">
                  <Sparkles size={28} />
                </div>

                <h3 className="text-xl font-semibold">
                  Hey, welcome!
                </h3>

                <p className="mt-2 max-w-[280px] text-sm leading-6 text-gray-400">
                  I'm Susan AI. Ask me anything about Susan's
                  background, technical skills, projects,
                  and experience.
                </p>

                <div className="mt-7 w-full space-y-2">
                  {suggestedQuestions.map((item) => (
                    <button
                      key={item}
                      type="button"
                      disabled={loading || !historyLoaded}
                      onClick={() => void sendMessage(item)}
                      className="w-full rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3 text-left text-sm text-gray-300 transition hover:border-white/30 hover:bg-white/[0.08]"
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

                  {/* Message Content */}
                  <div
                    className={`rounded-2xl px-4 py-3 text-sm leading-6 ${
                      message.role === "user"
                        ? "whitespace-pre-wrap bg-white text-black"
                        : "bg-white/[0.08] text-gray-200"
                    }`}
                  >
                    {message.role === "assistant" ? (
                      <div
                        className="
                          max-w-full overflow-x-auto
                          [&_p]:mb-3
                          [&_p:last-child]:mb-0
                          [&_h1]:mb-2
                          [&_h1]:mt-4
                          [&_h1]:text-lg
                          [&_h1]:font-semibold
                          [&_h2]:mb-2
                          [&_h2]:mt-3
                          [&_h2]:text-base
                          [&_h2]:font-semibold
                          [&_h3]:mb-2
                          [&_h3]:mt-3
                          [&_h3]:font-semibold
                          [&_strong]:font-semibold
                          [&_strong]:text-white
                          [&_ul]:my-2
                          [&_ul]:list-disc
                          [&_ul]:pl-5
                          [&_ol]:my-2
                          [&_ol]:list-decimal
                          [&_ol]:pl-5
                          [&_li]:my-1
                          [&_a]:text-blue-300
                          [&_a]:underline
                          [&_a]:underline-offset-2
                          [&_blockquote]:my-3
                          [&_blockquote]:border-l-2
                          [&_blockquote]:border-white/30
                          [&_blockquote]:pl-3
                          [&_pre]:my-3
                          [&_pre]:overflow-x-auto
                          [&_pre]:rounded-lg
                          [&_pre]:bg-black/40
                          [&_pre]:p-3
                          [&_code]:font-mono
                          [&_code]:text-xs
                          [&_table]:my-3
                          [&_table]:w-full
                          [&_th]:border
                          [&_th]:border-white/20
                          [&_th]:p-2
                          [&_td]:border
                          [&_td]:border-white/20
                          [&_td]:p-2
                        "
                      >
                        <Markdown
                          remarkPlugins={[remarkGfm]}
                          components={{
                            a: ({ href, children }) => (
                              <a
                                href={href}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-blue-300 hover:text-blue-200"
                              >
                                {children}
                              </a>
                            ),
                          }}
                        >
                          {message.content}
                        </Markdown>
                      </div>
                    ) : (
                      message.content
                    )}
                  </div>

                  {/* Source References */}
                  {message.role === "assistant" &&
                    message.sources &&
                    message.sources.length > 0 && (
                      <div className="mt-2 space-y-2">
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-gray-500">
                          Sources
                        </p>

                        <div className="flex flex-wrap gap-2">
                          {message.sources.map((source, i) => (
                            <span
                              key={`${source.file}-${source.section}-${i}`}
                              className="rounded-lg border border-white/10 px-2 py-1 text-[10px] text-gray-400"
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

            {/* Loading Indicator */}
            {loading && (
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <LoaderCircle size={16} className="animate-spin" />
                Susan AI is thinking...
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <form
            onSubmit={handleSubmit}
            className="border-t border-white/10 p-4"
          >
            <div className="flex items-center gap-2 rounded-xl border border-white/15 bg-white/[0.04] p-2 focus-within:border-white/40">

              <input
                type="text"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask about Susan..."
                maxLength={1000}
                disabled={loading || !historyLoaded}
                className="min-w-0 flex-1 bg-transparent px-2 py-2 text-sm text-white outline-none placeholder:text-gray-500 disabled:opacity-50"
              />

              <button
                type="submit"
                disabled={!question.trim() || loading || !historyLoaded}
                aria-label="Send message"
                className="flex h-10 w-10 items-center justify-center rounded-lg bg-white text-black transition hover:bg-gray-200 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Send size={17} />
              </button>

            </div>

            <p className="mt-3 text-center text-[10px] text-gray-500">
              Powered by Susan's personal knowledge base.
              Chat history is saved in this browser.
            </p>
          </form>
        </div>
      )}

      {/* Floating Button */}
      <button
        type="button"
        onClick={() => setIsOpen((current) => !current)}
        aria-label={isOpen ? "Close Susan AI" : "Open Susan AI"}
        aria-expanded={isOpen}
        title="Ask Susan AI"
        className="group flex h-14 w-14 items-center justify-center rounded-2xl border border-white/20 bg-black text-white shadow-[0_0_20px_rgba(255,255,255,0.13)] transition-all duration-300 hover:scale-105 hover:border-white/50 hover:shadow-[0_0_30px_rgba(255,255,255,0.3)]"
      >
        {isOpen ? (
          <X size={24} />
        ) : (
          <MessageCircle
            size={25}
            className="transition-transform duration-300 group-hover:scale-110"
          />
        )}
      </button>

    </div>
  );
}
