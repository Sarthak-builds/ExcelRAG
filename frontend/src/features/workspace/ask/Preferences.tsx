import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../../../api/client";
import { Button } from "../../../shared/kit/button";
import { Field, Notice } from "../../../shared/ui";

/** Long-term memory the person controls: short settings such as "my financial year starts in April".
 *  The API refuses GSTIN, PAN, email and phone. Delete removes it for good. */
export function Preferences() {
  const client = useQueryClient();
  const [text, setText] = useState("");
  const list = useQuery({ queryKey: ["preferences"], queryFn: () => api.preferences(), retry: false });
  const refresh = () => client.invalidateQueries({ queryKey: ["preferences"] });
  const add = useMutation({
    mutationFn: (t: string) => api.addPreference(t),
    onSuccess: () => {
      setText("");
      void refresh();
    },
  });
  const remove = useMutation({ mutationFn: (key: string) => api.deletePreference(key), onSuccess: () => void refresh() });

  if (list.isError) return <Notice title="Preferences are not available.">{list.error.message}</Notice>;
  return (
    <div>
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) add.mutate(text);
        }}
      >
        <Field label="Remember this" className="min-w-0 flex-1 basis-full" value={text} maxLength={300} onChange={(e) => setText(e.target.value)} />
        <Button type="submit" disabled={add.isPending || !text.trim()}>
          Save
        </Button>
      </form>
      {add.error ? <Notice title="Not saved.">{add.error.message}</Notice> : null}
      <ul className="mt-3 list-none p-0 text-sm">
        {(list.data ?? []).map((p) => (
          <li key={p.key} className="flex items-baseline justify-between gap-3 border-t border-line py-1.5">
            <span className="hi">{p.text}</span>
            <Button variant="ghost" size="sm" onClick={() => remove.mutate(p.key)} aria-label={`Delete: ${p.text}`}>
              Delete
            </Button>
          </li>
        ))}
        {list.data?.length === 0 ? <li className="text-ink-2">Nothing saved. Nothing is remembered between conversations.</li> : null}
      </ul>
    </div>
  );
}
