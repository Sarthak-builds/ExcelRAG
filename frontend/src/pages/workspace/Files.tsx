import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, isFinished } from "../api/client";
import { Badge, SubmitButton, Field, Notice, Section } from "../components/ui";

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
          <Field label="Access groups (comma separated)" value={groups} onChange={(e) => setGroups(e.target.value)} />
          <SubmitButton type="submit" busy={upload.isPending} disabled={!file}>
            {upload.isPending ? "Uploading…" : "Upload"}
          </SubmitButton>
        </form>
        {upload.error ? <Notice title="Upload failed.">{upload.error.message}</Notice> : null}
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
