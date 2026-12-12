import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { type WorkbookStatus, api, isFinished } from "../../../api/client";
import { Card } from "../../../shared/kit/card";
import { Badge, Field, Notice, SubmitButton } from "../../../shared/ui";

const STATUS_TONE: Record<string, "plain" | "mark" | "ok" | "stop"> = {
  queued: "plain",
  processing: "mark",
  ready: "ok",
  failed: "stop",
};

function FileRow({ file }: { file: WorkbookStatus }) {
  return (
    <tr className="border-t border-line">
      <td className="py-2 pr-4 font-medium">{file.name}</td>
      <td className="py-2 pr-4 font-mono text-sm">v{file.version}</td>
      <td className="py-2 pr-4"><Badge tone={STATUS_TONE[file.status] ?? "plain"}>{file.status}</Badge></td>
      <td className="py-2 text-sm text-ink-2">{file.is_current ? "current version" : "older version"}</td>
    </tr>
  );
}

export function FilesPage() {
  const client = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const [groups, setGroups] = useState("finance");
  const files = useQuery({
    queryKey: ["workbooks"],
    queryFn: () => api.workbooks(),
    retry: false,
    // The worker takes a job in the background: look again every 3 s until no file is waiting.
    refetchInterval: (query) => (query.state.data?.some((f) => !isFinished(f.status)) ? 3000 : false),
  });
  const upload = useMutation({
    mutationFn: (f: File) =>
      api.upload(
        f,
        groups.split(",").map((g) => g.trim()).filter(Boolean),
      ),
    onSuccess: () => {
      setFile(null);
      void client.invalidateQueries({ queryKey: ["workbooks"] });
    },
  });

  return (
    <div>
      <h1 className="text-3xl">Files</h1>
      <p className="mt-1 max-w-prose text-ink-2">
        Upload an .xlsx file. The API checks it and queues it. A worker reads it, splits it into row-groups and indexes it.
      </p>

      <Card title="Upload a workbook" note="Only people in the access groups you type can ever see these rows." className="mt-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (file) upload.mutate(file);
          }}
          className="flex flex-wrap items-end gap-3"
        >
          <label className="min-w-64 flex-1 text-sm text-ink-2">
            Workbook (.xlsx)
            <input
              type="file"
              accept=".xlsx"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="mt-1 block w-full rounded-md border border-dashed border-line bg-wash px-3 py-2 text-base text-ink"
            />
          </label>
          <Field label="Access groups, comma separated" value={groups} onChange={(e) => setGroups(e.target.value)} />
          <SubmitButton type="submit" busy={upload.isPending} disabled={!file}>
            {upload.isPending ? "Uploading…" : "Upload"}
          </SubmitButton>
        </form>
        {upload.error ? <Notice title="Upload failed.">{upload.error.message}</Notice> : null}
      </Card>

      <Card title="Your files" note="Newest first. Every version is kept; the current one answers questions." className="mt-6">
        {files.isLoading ? <p role="status" className="m-0 text-ink-2">Loading files…</p> : null}
        {files.isError ? <Notice title="Files are not available.">{files.error.message}</Notice> : null}
        {files.data && files.data.length === 0 ? (
          <p className="m-0 text-ink-2">No files yet. Upload a workbook above, then ask about it in Ask.</p>
        ) : null}
        {files.data && files.data.length > 0 ? (
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="text-sm text-ink-2">
                <th className="pb-2 pr-4 font-medium">Name</th>
                <th className="pb-2 pr-4 font-medium">Version</th>
                <th className="pb-2 pr-4 font-medium">Status</th>
                <th className="pb-2 font-medium">Role</th>
              </tr>
            </thead>
            <tbody>
              {files.data.map((f) => <FileRow key={f.id} file={f} />)}
            </tbody>
          </table>
        ) : null}
        {files.data?.some((f) => f.status === "ready") ? (
          <p className="mb-0 mt-3 text-sm"><a href="#/app/ask">Ask a question about your files.</a></p>
        ) : null}
      </Card>
    </div>
  );
}
