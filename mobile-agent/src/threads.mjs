// Almacén de hilos en memoria (con búsqueda por metadatos) para createEmbedServer.
export class MemoryThreads {
  #m = new Map();
  async get(id) {
    const t = this.#m.get(id);
    if (!t) { const e = new Error(`Thread ${id} not found`); e.status = 404; throw e; }
    return t.thread;
  }
  async set(id, { kind, metadata }) {
    const now = new Date().toISOString();
    const prev = this.#m.get(id);
    const meta = kind === "patch" && prev ? { ...prev.thread.metadata, ...(metadata ?? {}) } : { ...(prev?.thread.metadata ?? {}), ...(metadata ?? {}) };
    const thread = { thread_id: id, metadata: meta, created_at: prev?.thread.created_at ?? now, updated_at: now, status: "idle", values: null };
    this.#m.set(id, { thread });
    return thread;
  }
  async delete(id) { this.#m.delete(id); }
  async *search({ metadata, limit, offset, sortBy, sortOrder }) {
    let all = [...this.#m.values()].map((x) => x.thread).filter((t) =>
      !metadata || Object.entries(metadata).every(([k, v]) => JSON.stringify(t.metadata?.[k]) === JSON.stringify(v)));
    all.sort((a, b) => (a[sortBy] < b[sortBy] ? -1 : 1) * (sortOrder === "asc" ? 1 : -1));
    const total = all.length;
    for (const thread of all.slice(offset, offset + limit)) yield { thread, total };
  }
}
