import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it } from "vitest";
import { THEME_STORAGE_KEY, ThemeSwitcher } from "@/components/ui/ThemeSwitcher";

beforeEach(() => {
  document.documentElement.setAttribute("data-theme", "light");
  localStorage.clear();
});

it("switches the theme and remembers it", async () => {
  render(<ThemeSwitcher />);
  expect(screen.getByRole("button", { name: "Light" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByRole("button", { name: "Dark" }));
  expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
  expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");
  // the button state follows the <html> attribute through a MutationObserver (asynchronous)
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Dark" })).toHaveAttribute("aria-pressed", "true"),
  );
  expect(screen.getByRole("button", { name: "Light" })).toHaveAttribute("aria-pressed", "false");
});
