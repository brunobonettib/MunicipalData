import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { formatMoney, StatusBadge } from "./ui";

describe("financial presentation", () => {
  it("formats money in Brazilian reais without floating point calculations", () => {
    expect(formatMoney("1234567.89")).toContain("1.234.567,89");
  });

  it("translates domain status for the interface", () => {
    render(<StatusBadge status="SCHEDULED" />);
    expect(screen.getByText("Agendado")).toBeInTheDocument();
  });
});
