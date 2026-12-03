import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { formatMoney, sumMoney } from "../lib/money";
import { StatusBadge } from "./ui";

describe("financial presentation", () => {
  it("formats money in Brazilian reais without floating point calculations", () => {
    expect(formatMoney("1234567.89")).toContain("1.234.567,89");
    expect(formatMoney("99999999999999.99")).toBe("R$ 99.999.999.999.999,99");
    expect(sumMoney(["99999999999999.99", "0.01", "-0.01"])).toBe(
      "99999999999999.99",
    );
  });

  it("translates domain status for the interface", () => {
    render(<StatusBadge status="SCHEDULED" />);
    expect(screen.getByText("Agendado")).toBeInTheDocument();
  });
});
