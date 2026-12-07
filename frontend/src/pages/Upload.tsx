import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, isFinished } from "../api/client";
import { Badge, Section } from "../components/ui";

const STEPS = ["queued", "processing", "ready"] as const;

export function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [groups, setGroups] = useState("finance");
  const upload = useMutation({
    mutationFn: (f: File) =>
      api.upload(
        f,
        groups.split(",").map((g) => g.trim()).filter(Boolean),
      ),
  });
  const id = upload.data?.workbook_id;
  // The worker takes the job in the background: ask for the status every 2 s until it is over.
  const status = useQuery({
    queryKey: ["workbook-status", id],
    queryFn: () => api.status(id as string),
    enabled: id !== undefined,
    refetchInterval: (query) => (query.state.data && isFinished(query.state.data.status) ? false : 2000),
  });
  const current = status.data?.status ?? upload.data?.status;

  return (
    <div>
      <h1 className="text-4xl">Upload</h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Send an .xlsx file. The API checks it, queues it, and a worker reads, splits and indexes it. This screen calls the
        running API; it needs Postgres and the worker (<code>make dev</code>).
      </p>
      <Section title="File" note="Only people in the access groups you type can ever see these rows.">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (file) upload.mutate(file);
          }}
          className="flex flex-wrap gap-3 items-end"
        >
          <label className="text-sm text-ink-2">
            Workbook (.xlsx)
            <input
              type="file"
              accept=".xlsx"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="mt-1 block text-base text-ink"
            />
          </label>
          <label className="text-sm text-ink-2">
            Access groups (comma separated)
            <input
              value={groups}
              onChange={(e) => setGroups(e.target.value)}
              className="mt-1 block rounded-sm border border-rule bg-paper px-3 py-2 text-base text-ink"
            />
          </label>
          <button
            type="submit"
            disabled={!file || upload.isPending}
            className="rounded-sm bg-ink text-paper px-4 py-2 font-medium disabled:opacity-50"
          >
            {upload.isPending ? "Uploading…" : "Upload"}
          </button>
        </form>
        {upload.error ? (
          <div role="alert" className="mt-4 border border-stop rounded-sm p-3 text-stop">
            <p className="font-medium">Upload failed.</p>
            <p className="text-sm">{upload.error.message}</p>
          </div>
        ) : null}
      </Section>
      {current ? (
        <Section title="Progress" note="Queued, then processing, then ready.">
          <ol className="flex flex-wrap gap-2 p-0 list-none">
            {STEPS.map((step) => (
              <li key={step}>
                <Badge tone={step === current ? "mark" : current === "ready" ? "ok" : "plain"}>{step}</Badge>
              </li>
            ))}
            {current === "failed" ? <li><Badge tone="stop">failed</Badge></li> : null}
          </ol>
          {status.data ? (
            <p className="mt-3 text-sm text-ink-2">
              {status.data.name} · version {status.data.version} {status.data.is_current ? "· current" : ""}
            </p>
          ) : null}
          {current === "ready" ? (
            <p className="mt-3">
              Ready. <a href="#/ask">Ask a question about it.</a>
            </p>
          ) : null}
        </Section>
      ) : null}
    </div>
  );
}
