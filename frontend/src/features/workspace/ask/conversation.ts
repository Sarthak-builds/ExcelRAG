// The rules for the two conversation buttons, apart from the screen so a test can read them.

export type ConversationView = {
  turns: number;
  threadId: string | undefined; // the id the server gave back; none when its memory is off
  question: string; // what is typed in the form
  hasError: boolean; // an error box is on the screen
  forgetting: boolean; // a forget request is running
};

/** "New conversation" clears the screen, so it works whenever the screen holds something. */
export function canStartNew(view: ConversationView): boolean {
  return view.turns > 0 || view.hasError || view.question.trim() !== "";
}

/** "Forget" deletes the conversation on the server, so it needs the server's thread id. */
export function canForget(view: ConversationView): boolean {
  return view.threadId !== undefined && !view.forgetting;
}

/** Why "Forget" is off, in words the person can act on. Empty when it is on. */
export function forgetHint(view: ConversationView): string | undefined {
  if (view.threadId !== undefined) return undefined;
  if (view.turns > 0) return "This server does not keep conversations, so there is nothing to forget.";
  return "A conversation starts with your first question.";
}

/** A 404 on a thread means it was deleted or it expired: the next question starts a new one. */
export function threadIsGone(error: unknown): boolean {
  return typeof error === "object" && error !== null && "status" in error && error.status === 404;
}
