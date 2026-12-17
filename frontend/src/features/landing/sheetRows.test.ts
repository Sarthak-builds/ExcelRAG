import { describe, expect, it } from "vitest";
import { parseRowGroup } from "./sheetRows";

const TEXT = [
  "[Workbook: Ledger_FY24-25.xlsx › Sheet: Ledger › Table: Ledger!A1:E151 › Rows 10–18]",
  "Columns: Date | Voucher No | Party | Dr | Cr",
  "Row 10: Date: 2024-11-10 | Voucher No: V/24-25/0009 | Party: Mehta Plastics | Cr: 3403.09",
  "Row 11: Date: 2024-06-29 | Voucher No: V/24-25/0010 | Party: Mehta Plastics | Cr: 10317.32",
].join("\n");

describe("parseRowGroup", () => {
  it("reads the column names from the Columns line", () => {
    expect(parseRowGroup(TEXT).columns).toEqual(["Date", "Voucher No", "Party", "Dr", "Cr"]);
  });

  it("keeps the Excel row number of each row", () => {
    expect(parseRowGroup(TEXT).rows.map((r) => r.row)).toEqual([10, 11]);
  });

  it("leaves a cell empty when the row does not name that column", () => {
    expect(parseRowGroup(TEXT).rows[0]?.cells).toEqual(["2024-11-10", "V/24-25/0009", "Mehta Plastics", "", "3403.09"]);
  });

  it("returns no rows when the text has no Row lines", () => {
    expect(parseRowGroup("nothing here")).toEqual({ columns: [], rows: [] });
  });
});
