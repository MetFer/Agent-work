import React, { useEffect, useMemo, useState } from "react";
import { apiGet, apiPost } from "./api";

type Task = {
  id: string;
  title: string;
  goal: string;
  status: string;
  error?: string | null;
  created_at: string;
};

type TaskEvent = {
  id: string;
  seq: number;
  type: string;
  payload: Record<string, unknown>;
  created_at: string;
};

type KBHit = { chunk_id: string; score: number; content: string; meta: Record<string, unknown> };

export function App() {
  const [tab, setTab] = useState<"tasks" | "kb" | "templates" | "memory">("tasks");
  return (
    <div style={{ fontFamily: "ui-sans-serif, system-ui", padding: 24, maxWidth: 1100, margin: "0 auto" }}>
      <header style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 18 }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>Agent Workbench</div>
        <button onClick={() => setTab("tasks")} disabled={tab === "tasks"}>
          任务
        </button>
        <button onClick={() => setTab("kb")} disabled={tab === "kb"}>
          知识库
        </button>
        <button onClick={() => setTab("templates")} disabled={tab === "templates"}>
          模板
        </button>
        <button onClick={() => setTab("memory")} disabled={tab === "memory"}>
          记忆
        </button>
      </header>

      {tab === "tasks" ? <TasksView /> : null}
      {tab === "kb" ? <KBView /> : null}
      {tab === "templates" ? <TemplatesView /> : null}
      {tab === "memory" ? <MemoryView /> : null}
    </div>
  );
}

function TasksView() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [title, setTitle] = useState("资料精读总结");
  const [goal, setGoal] = useState("请基于我的知识库资料，完成技术资料精读总结，并输出要点与引用证据。");
  const [selected, setSelected] = useState<Task | null>(null);
  const [events, setEvents] = useState<TaskEvent[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    const list = await apiGet<Task[]>("/api/tasks");
    setTasks(list);
    if (selected) {
      const latest = list.find((t) => t.id === selected.id) ?? selected;
      setSelected(latest);
      const evts = await apiGet<TaskEvent[]>(`/api/tasks/${selected.id}/events`);
      setEvents(evts);
    }
  }

  useEffect(() => {
    refresh().catch((e) => setError(String(e)));
    const t = setInterval(() => refresh().catch(() => {}), 2000);
    return () => clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected?.id]);

  async function create() {
    setError(null);
    try {
      const task = await apiPost<Task>("/api/tasks", { title, goal });
      setSelected(task);
      await refresh();
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1.4fr", gap: 16 }}>
      <section style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
        <div style={{ fontWeight: 700, marginBottom: 8 }}>创建任务</div>
        <div style={{ display: "grid", gap: 8 }}>
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="标题" />
          <textarea value={goal} onChange={(e) => setGoal(e.target.value)} rows={6} placeholder="目标描述" />
          <button onClick={create}>运行</button>
          {error ? <div style={{ color: "crimson" }}>{error}</div> : null}
        </div>

        <div style={{ fontWeight: 700, marginTop: 14, marginBottom: 8 }}>任务列表</div>
        <div style={{ display: "grid", gap: 8 }}>
          {tasks.map((t) => (
            <button
              key={t.id}
              onClick={() => setSelected(t)}
              style={{
                textAlign: "left",
                padding: 10,
                borderRadius: 8,
                border: selected?.id === t.id ? "2px solid #111" : "1px solid #ddd",
                background: "#fff"
              }}
            >
              <div style={{ fontWeight: 600 }}>{t.title}</div>
              <div style={{ fontSize: 12, opacity: 0.75 }}>{t.status}</div>
            </button>
          ))}
        </div>
      </section>

      <section style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
        <div style={{ fontWeight: 700, marginBottom: 8 }}>执行回放</div>
        {selected ? (
          <div style={{ display: "grid", gap: 8 }}>
            <div>
              <div style={{ fontWeight: 600 }}>{selected.title}</div>
              <div style={{ fontSize: 12, opacity: 0.75 }}>{selected.id}</div>
            </div>
            <div style={{ fontSize: 13, opacity: 0.9 }}>{selected.goal}</div>
            <div style={{ borderTop: "1px solid #eee", paddingTop: 10 }}>
              {events.length === 0 ? (
                <div style={{ opacity: 0.7 }}>暂无事件</div>
              ) : (
                events.map((e) => (
                  <div key={e.id} style={{ marginBottom: 10 }}>
                    <div style={{ fontSize: 12, opacity: 0.8 }}>
                      #{e.seq} {e.type}
                    </div>
                    <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>
                      {JSON.stringify(e.payload, null, 2)}
                    </pre>
                  </div>
                ))
              )}
            </div>
          </div>
        ) : (
          <div style={{ opacity: 0.7 }}>选择一个任务查看事件流</div>
        )}
      </section>
    </div>
  );
}

function KBView() {
  const [mode, setMode] = useState<"web" | "search">("web");
  return (
    <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
      <div style={{ display: "flex", gap: 10, marginBottom: 12 }}>
        <button onClick={() => setMode("web")} disabled={mode === "web"}>
          抓取网页入库
        </button>
        <button onClick={() => setMode("search")} disabled={mode === "search"}>
          检索
        </button>
      </div>
      {mode === "web" ? <KBIngestWeb /> : <KBSearch />}
    </div>
  );
}

function KBIngestWeb() {
  const [url, setUrl] = useState("");
  const [out, setOut] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  async function ingest() {
    setError(null);
    setOut("");
    try {
      const res = await apiPost<{ document_id: string; chunks: number }>("/api/kb/ingest/web", { url });
      setOut(`document_id=${res.document_id}, chunks=${res.chunks}`);
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <div style={{ display: "grid", gap: 8 }}>
      <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://..." />
      <button onClick={ingest}>入库</button>
      {out ? <div style={{ opacity: 0.8 }}>{out}</div> : null}
      {error ? <div style={{ color: "crimson" }}>{error}</div> : null}
    </div>
  );
}

function KBSearch() {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<KBHit[]>([]);
  const [error, setError] = useState<string | null>(null);

  const sorted = useMemo(() => [...hits].sort((a, b) => b.score - a.score), [hits]);

  async function search() {
    setError(null);
    setHits([]);
    try {
      const res = await apiPost<{ hits: KBHit[] }>("/api/kb/search", { query, top_k: 5 });
      setHits(res.hits);
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <div style={{ display: "grid", gap: 10 }}>
      <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="输入检索问题..." />
      <button onClick={search}>检索</button>
      {error ? <div style={{ color: "crimson" }}>{error}</div> : null}
      <div style={{ display: "grid", gap: 10 }}>
        {sorted.map((h) => (
          <div key={h.chunk_id} style={{ border: "1px solid #eee", borderRadius: 8, padding: 10 }}>
            <div style={{ fontSize: 12, opacity: 0.8 }}>score={h.score.toFixed(4)}</div>
            <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{h.content}</pre>
          </div>
        ))}
      </div>
    </div>
  );
}

type Template = { id: string; name: string; description: string; template_json: Record<string, unknown> };

function TemplatesView() {
  const [items, setItems] = useState<Template[]>([]);
  const [name, setName] = useState("自定义模板");
  const [description, setDescription] = useState("描述一下这个模板的用途");
  const [goalPrefix, setGoalPrefix] = useState("请输出结构化结果，并尽量引用我的知识库证据。");
  const [error, setError] = useState<string | null>(null);
  const [taskTitle, setTaskTitle] = useState("使用模板创建任务");
  const [taskGoal, setTaskGoal] = useState("补充你的具体目标（可选），模板会作为前置约束。");
  const [selected, setSelected] = useState<Template | null>(null);

  async function refresh() {
    const list = await apiGet<Template[]>("/api/templates");
    setItems(list);
    if (selected) {
      setSelected(list.find((t) => t.id === selected.id) ?? selected);
    }
  }

  useEffect(() => {
    refresh().catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function createTemplate() {
    setError(null);
    try {
      await apiPost<Template>("/api/templates", {
        name,
        description,
        template_json: { title: name, goal_prefix: goalPrefix }
      });
      await refresh();
    } catch (e) {
      setError(String(e));
    }
  }

  async function createTaskFromTemplate() {
    if (!selected) return;
    setError(null);
    try {
      await apiPost<Task>("/api/tasks", { title: taskTitle, goal: taskGoal, template_id: selected.id });
      setError("已创建任务（请到“任务”页查看执行回放）");
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
      <section style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
        <div style={{ fontWeight: 700, marginBottom: 8 }}>新建模板</div>
        <div style={{ display: "grid", gap: 8 }}>
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="模板名称" />
          <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="模板描述" />
          <textarea value={goalPrefix} onChange={(e) => setGoalPrefix(e.target.value)} rows={5} placeholder="goal_prefix" />
          <button onClick={createTemplate}>保存模板</button>
          {error ? <div style={{ color: error.startsWith("已创建") ? "green" : "crimson" }}>{error}</div> : null}
        </div>
      </section>

      <section style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
        <div style={{ fontWeight: 700, marginBottom: 8 }}>模板列表与复用</div>
        <div style={{ display: "grid", gap: 8, marginBottom: 10 }}>
          {items.map((t) => (
            <button
              key={t.id}
              onClick={() => setSelected(t)}
              style={{
                textAlign: "left",
                padding: 10,
                borderRadius: 8,
                border: selected?.id === t.id ? "2px solid #111" : "1px solid #ddd",
                background: "#fff"
              }}
            >
              <div style={{ fontWeight: 600 }}>{t.name}</div>
              <div style={{ fontSize: 12, opacity: 0.75 }}>{t.description}</div>
            </button>
          ))}
        </div>

        <div style={{ fontWeight: 700, marginBottom: 8 }}>用选中模板创建任务</div>
        <div style={{ display: "grid", gap: 8 }}>
          <input value={taskTitle} onChange={(e) => setTaskTitle(e.target.value)} placeholder="任务标题" />
          <textarea value={taskGoal} onChange={(e) => setTaskGoal(e.target.value)} rows={4} placeholder="任务目标（可选）" />
          <button onClick={createTaskFromTemplate} disabled={!selected}>
            创建任务
          </button>
          {selected ? (
            <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12, opacity: 0.85 }}>
              {JSON.stringify(selected.template_json, null, 2)}
            </pre>
          ) : (
            <div style={{ opacity: 0.7 }}>先选择一个模板</div>
          )}
        </div>
      </section>
    </div>
  );
}

type MemoryItem = { id: string; title: string; content: string; tags: Record<string, unknown> };

function MemoryView() {
  const [items, setItems] = useState<MemoryItem[]>([]);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<{ id: string; score: number; title: string; content: string; tags: Record<string, unknown> }[]>(
    []
  );
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    const list = await apiGet<MemoryItem[]>("/api/memory");
    setItems(list);
  }

  useEffect(() => {
    refresh().catch((e) => setError(String(e)));
  }, []);

  async function search() {
    setError(null);
    setHits([]);
    try {
      const res = await apiPost<{ hits: typeof hits }>("/api/memory/search", { query, top_k: 8 });
      setHits(res.hits);
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
      <section style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
        <div style={{ fontWeight: 700, marginBottom: 8 }}>最近记忆</div>
        <div style={{ display: "grid", gap: 10 }}>
          {items.map((m) => (
            <div key={m.id} style={{ border: "1px solid #eee", borderRadius: 8, padding: 10 }}>
              <div style={{ fontWeight: 600 }}>{m.title}</div>
              <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{m.content}</pre>
            </div>
          ))}
        </div>
      </section>

      <section style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12 }}>
        <div style={{ fontWeight: 700, marginBottom: 8 }}>记忆检索</div>
        <div style={{ display: "grid", gap: 8 }}>
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="输入检索问题..." />
          <button onClick={search}>检索</button>
          {error ? <div style={{ color: "crimson" }}>{error}</div> : null}
        </div>
        <div style={{ marginTop: 10, display: "grid", gap: 10 }}>
          {hits.map((h) => (
            <div key={h.id} style={{ border: "1px solid #eee", borderRadius: 8, padding: 10 }}>
              <div style={{ fontSize: 12, opacity: 0.8 }}>score={h.score.toFixed(4)}</div>
              <div style={{ fontWeight: 600 }}>{h.title}</div>
              <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{h.content}</pre>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

