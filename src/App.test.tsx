import React from "react";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import App from "./App";

const json = (body: unknown, status = 200) =>
  Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) } as Response);

const fakeServer = (url: RequestInfo | URL, init?: RequestInit) => {
  const path = String(url);
  if (path.startsWith("/api/health")) {
    return json({ status: "ok", llm_configured: true, model: "claude-sonnet-5-5", jira_configured: false });
  }
  if (path.startsWith("/api/tip")) {
    const offset = Number(new URL(path, "http://x").searchParams.get("offset"));
    return json({ date: "2026-11-18", topic: `topic ${offset}`, tip: `**Tip number ${offset}.** Never test in *production*.` });
  }
  if (path.startsWith("/api/chat")) {
    const { messages } = JSON.parse(String(init?.body));
    return json({ reply: `Answer to: ${messages[messages.length - 1].text}` });
  }
  if (path.startsWith("/api/stories/explain")) return json({ explanation: "**What it asks for** - an email on every Lead." });
  return json({ detail: "Jira is not connected yet." }, 503);
};

// CRA resets mock implementations before every test, so the mock is created in beforeEach.
let fetchMock: jest.Mock;

beforeEach(() => {
  window.localStorage.clear();
  fetchMock = jest.fn(fakeServer);
  global.fetch = fetchMock as unknown as typeof fetch;
});

const chatCalls = () => fetchMock.mock.calls.filter(([u]) => String(u).startsWith("/api/chat"));

test("shows the tabs, the welcome screen and the server status", async () => {
  render(<App />);
  for (const name of ["Chat", "Daily Tips", "Documents", "User Stories"]) {
    expect(screen.getByRole("tab", { name })).toBeInTheDocument();
  }
  expect(screen.getByText("Hi, I’m Buddy")).toBeInTheDocument();
  expect(await screen.findByText("Online")).toBeInTheDocument();
});

test("a suggestion sends a question and keeps the conversation history", async () => {
  render(<App />);
  fireEvent.click(screen.getByText("How do I test a validation rule?"));
  expect(await screen.findByText("Answer to: How do I test a validation rule?")).toBeInTheDocument();

  const box = screen.getByLabelText("Your question");
  fireEvent.change(box, { target: { value: "Give me an example" } });
  fireEvent.keyDown(box, { key: "Enter" });
  expect(await screen.findByText("Answer to: Give me an example")).toBeInTheDocument();

  const sent = JSON.parse(String(chatCalls()[1][1]?.body)).messages;
  expect(sent.map((m: { role: string }) => m.role)).toEqual(["user", "assistant", "user"]);
});

test("Shift+Enter does not send", () => {
  render(<App />);
  const box = screen.getByLabelText("Your question");
  fireEvent.change(box, { target: { value: "line one" } });
  fireEvent.keyDown(box, { key: "Enter", shiftKey: true });
  expect(chatCalls()).toHaveLength(0);
});

test("answers can be rated, and the rating is remembered for evaluation", async () => {
  render(<App />);
  fireEvent.click(screen.getByText("What is Salesforce, in simple terms?"));
  await screen.findByText("Answer to: What is Salesforce, in simple terms?");
  const up = screen.getByRole("button", { name: "Helpful" });
  fireEvent.click(up);
  expect(up).toHaveAttribute("aria-pressed", "true");
  const log = JSON.parse(window.localStorage.getItem("sb.feedback.v1") || "[]");
  expect(log[0]).toMatchObject({ question: "What is Salesforce, in simple terms?", rating: "up" });
});

test("tips can be browsed, saved, and sent to the chat", async () => {
  render(<App />);
  fireEvent.click(screen.getByRole("tab", { name: "Daily Tips" }));
  expect(await screen.findByText("Tip number 0.")).toBeInTheDocument();
  expect(screen.getByText("production").tagName).toBe("EM");

  fireEvent.click(screen.getByRole("button", { name: /Next/ }));
  expect(await screen.findByText("Tip number 1.")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /Save/ }));
  const saved = screen.getByRole("complementary", { name: "Saved tips" });
  expect(within(saved).getByText("Tip number 1. Never test in production.")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /Ask Buddy about this/ }));
  expect(await screen.findByText(/Answer to: Can you explain more about topic 1/)).toBeInTheDocument();
});

test("documents can be searched", () => {
  render(<App />);
  fireEvent.click(screen.getByRole("tab", { name: "Documents" }));
  fireEvent.change(screen.getByLabelText("Search documents"), { target: { value: "architecture" } });
  expect(screen.getByText("System Architecture")).toBeInTheDocument();
  expect(screen.queryByText("Project Overview")).not.toBeInTheDocument();
});

test("Jira lookup shows a clear message when Jira is not connected", async () => {
  render(<App />);
  fireEvent.click(screen.getByRole("tab", { name: "User Stories" }));
  fireEvent.change(screen.getByLabelText("Jira story key"), { target: { value: "abc-1" } });
  fireEvent.click(screen.getByText("Fetch Story"));
  await waitFor(() => expect(screen.getByText("Jira is not connected yet.")).toBeInTheDocument());
});

test("a pasted story is explained", async () => {
  render(<App />);
  fireEvent.click(screen.getByRole("tab", { name: "User Stories" }));
  fireEvent.click(screen.getByRole("tab", { name: /Paste a story/ }));
  fireEvent.click(screen.getByText("Fill in an example"));
  fireEvent.click(screen.getByRole("button", { name: /Explain it/ }));
  expect(await screen.findByText("What it asks for")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Require an email address on Lead" })).toBeInTheDocument();
});
