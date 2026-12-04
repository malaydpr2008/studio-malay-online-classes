import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorState } from "@/components/ui/ErrorState";
import { OfflineBanner } from "@/components/ui/OfflineBanner";
import { ReadOnlyNotice } from "@/components/ui/ReadOnlyNotice";
import { ApiError } from "@/lib/errors";

// Shared UI states (docs/07-ui-and-information-architecture.md §7; contracts/ui.md §0).
// Vitest runs without globals, so Testing Library cannot clean up on its own.
afterEach(cleanup);

describe("EmptyState", () => {
  it("shows one sentence and the action", () => {
    const onClick = vi.fn();
    render(
      <EmptyState
        message="No universes yet. Start your first one."
        action={<Button onClick={onClick}>New universe</Button>}
      />,
    );
    expect(screen.getByText("No universes yet. Start your first one.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "New universe" }));
    expect(onClick).toHaveBeenCalledOnce();
  });

  it("works without an action", () => {
    render(<EmptyState message="No archived universes." />);
    expect(screen.getByText("No archived universes.")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});

describe("ErrorState", () => {
  it("shows the API detail as an alert and retries", () => {
    const onRetry = vi.fn();
    const error = new ApiError(500, { type: "server_error", detail: "Something broke." });
    render(<ErrorState error={error} onRetry={onRetry} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Something broke.");
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it("shows the network copy when there is no response", () => {
    render(<ErrorState error={new TypeError("Failed to fetch")} onRetry={() => {}} />);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Could not reach the server. Check your connection and try again.",
    );
  });
});

describe("OfflineBanner", () => {
  const onLine = vi.spyOn(navigator, "onLine", "get");
  afterEach(() => onLine.mockReset());

  it("is an empty status region while online", () => {
    onLine.mockReturnValue(true);
    render(<OfflineBanner />);
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
  });

  it("appears when the browser goes offline and hides again when back online", () => {
    onLine.mockReturnValue(true);
    render(<OfflineBanner />);
    onLine.mockReturnValue(false);
    act(() => {
      window.dispatchEvent(new Event("offline"));
    });
    expect(screen.getByRole("status")).toHaveTextContent(
      "You're offline. Changes can't be saved until you're back online.",
    );
    onLine.mockReturnValue(true);
    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
  });
});

describe("ReadOnlyNotice", () => {
  it("is a status with the message and optional action", () => {
    render(
      <ReadOnlyNotice
        message="This universe is archived. Unarchive it to make changes."
        action={<Button variant="outline">Unarchive</Button>}
      />,
    );
    expect(screen.getByRole("status")).toHaveTextContent(
      "This universe is archived. Unarchive it to make changes.",
    );
    expect(screen.getByRole("button", { name: "Unarchive" })).toBeInTheDocument();
  });

  it("has no action for readers", () => {
    render(<ReadOnlyNotice message="You can read this universe but not change it." />);
    expect(screen.getByRole("status")).toHaveTextContent(
      "You can read this universe but not change it.",
    );
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
