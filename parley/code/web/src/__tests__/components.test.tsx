import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { TermSheetCard } from "../components/TermSheetCard";
import { ClaimChips } from "../components/ClaimChips";
import { ChatList } from "../components/ChatList";
import { eur, eurUnit, initials } from "../lib/format";
import type { ThreadChat } from "../types";

const sheet = {
  term_sheet_id: "offer:1",
  terms: { unit_price: 138.01, payment_days: 60, effective_date: "2026-11-01" },
  c: 1154723.73,
  breakdown: { price: 1100000, payment_terms: 4000, freight: 20619.5, quality: 0 },
};

describe("TermSheetCard", () => {
  it("shows terms and the total cost C", () => {
    render(<TermSheetCard sheet={sheet} highlight />);
    expect(screen.getByText("€138.01")).toBeInTheDocument();
    expect(screen.getByText("60 days")).toBeInTheDocument();
    expect(screen.getByText(/1,154,724/)).toBeInTheDocument();
    expect(screen.getByText("Standing offer")).toBeInTheDocument();
  });
  it("expands the cost breakdown", () => {
    render(<TermSheetCard sheet={sheet} />);
    expect(screen.queryByText("Freight")).not.toBeInTheDocument();
    fireEvent.click(screen.getByText("Cost breakdown"));
    expect(screen.getByText("Freight")).toBeInTheDocument();
    expect(screen.queryByText("Quality")).not.toBeInTheDocument(); // zero parts are hidden
  });
});

describe("ClaimChips", () => {
  it("renders one chip per checked claim with its result in the title", () => {
    render(
      <ClaimChips
        claims={[
          { sentence: "Should-cost is 132.64", refs: ["cost:310010"], result: "verified" },
          { sentence: "Wrong", refs: ["ctr:1"], result: "contradicted" },
          { sentence: "Again", refs: ["ctr:2"], result: "duplicate" },
        ]}
      />,
    );
    const chips = screen.getByTestId("claim-chips").children;
    expect(chips).toHaveLength(3);
    expect(chips[0].getAttribute("title")).toMatch(/^Verified/);
    expect(chips[1].className).toMatch(/red/);
  });
  it("renders nothing without claims", () => {
    const { container } = render(<ClaimChips claims={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});

const mk = (over: Partial<ThreadChat>): ThreadChat => ({
  chat_id: "thread--P01--70110",
  case_id: "case:P01",
  case_title: "Volute casing: price increase",
  case_type: "price_increase",
  type_label: "Price ↑",
  case_status: "running",
  supplier_id: "sup:70110",
  supplier_name: "Gießerei Brandlhuber GmbH",
  category: "castings",
  status: "open",
  preview: "Our offer: price EUR 148.06",
  last_ts: Date.now() / 1000,
  unread: 3,
  saved_eur: 12000,
  category_goal: "stabilise",
  ...over,
});

describe("ChatList", () => {
  it("groups RFQ bidders under one case and reports selection", () => {
    const onSelect = vi.fn();
    render(
      <ChatList
        selectedId="thread--P05--b"
        onSelect={onSelect}
        threads={[
          mk({ chat_id: "thread--P05--a", case_id: "case:P05", supplier_name: "Alpha AG", type_label: "RFQ" }),
          mk({ chat_id: "thread--P05--b", case_id: "case:P05", supplier_name: "Beta GmbH", type_label: "RFQ", unread: 0 }),
          mk({}),
        ]}
      />,
      { wrapper: MemoryRouter },
    );
    expect(screen.getAllByTestId("thread-row")).toHaveLength(3);
    expect(screen.getByText("2 bidders")).toBeInTheDocument();
    expect(screen.getByText("Beta GmbH").closest("button")).toHaveAttribute("aria-current", "true");
    fireEvent.click(screen.getByText("Alpha AG"));
    expect(onSelect).toHaveBeenCalledWith("thread--P05--a");
  });
  it("shows unread counts and saved money", () => {
    render(<ChatList selectedId={null} onSelect={() => {}} threads={[mk({})]} />);
    expect(screen.getByTestId("unread")).toHaveTextContent("3");
    expect(screen.getByText(/saved €12k/)).toBeInTheDocument();
  });
});

describe("format", () => {
  it("formats euros", () => {
    expect(eur(1234567)).toBe("€1,234,567");
    expect(eurUnit(138.5)).toBe("€138.50");
    expect(eur(null)).toBe("–");
  });
  it("makes initials without legal forms", () => {
    expect(initials("Gießerei Brandlhuber GmbH & Co. KG")).toBe("GB");
  });
});
