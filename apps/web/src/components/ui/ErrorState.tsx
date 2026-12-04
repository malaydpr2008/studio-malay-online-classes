import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/errors";
import { cn } from "@/lib/utils";

/** contracts/ui.md §0 Network failure (no response from the server). */
export const NETWORK_ERROR_MESSAGE =
  "Could not reach the server. Check your connection and try again.";

/** The text to show for a failed request: the API's `detail` (playbook §8), or the network copy. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError)
    return error.type === "network_error" ? NETWORK_ERROR_MESSAGE : error.message;
  // fetch() rejects with a TypeError when there is no response at all
  if (error instanceof TypeError) return NETWORK_ERROR_MESSAGE;
  if (error instanceof Error && error.message) return error.message;
  return NETWORK_ERROR_MESSAGE;
}

/** Error state (docs/07 §7): plain message from the API `detail` + "Try again". */
export function ErrorState({
  error,
  onRetry,
  className,
}: {
  error: unknown;
  onRetry: () => void;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-start gap-3 rounded-md border border-subtle bg-paper p-6",
        className,
      )}
    >
      <p role="alert" className="leading-[1.75] break-words text-primary">
        {errorMessage(error)}
      </p>
      <Button type="button" variant="outline" onClick={onRetry}>
        Try again
      </Button>
    </div>
  );
}
