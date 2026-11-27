"""Generate deterministic synthetic CSV and XLSX inputs for ETL demonstrations."""

import csv
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

PROJECT_ROOT = Path(__file__).resolve().parents[4]
SAMPLE_DIRECTORY = PROJECT_ROOT / "data" / "samples"

HEADERS = [
    "Identificador Externo",
    "Cód. IBGE",
    "Nome do Município",
    "Órgão",
    "Nº Convênio",
    "Objeto",
    "Valor Total",
    "Data Início",
    "Data Fim",
    "Situação",
]

SYNTHETIC_ROWS: list[list[object]] = [
    [
        "DEMO-001",
        "4205407",
        "Florianópolis",
        "Órgão Demonstrativo A",
        "CONV-DEMO-001",
        "[DADO SINTÉTICO] Modernização administrativa",
        "R$ 1.234.567,89",
        "01/02/2026",
        "31/12/2026",
        "Ativo",
    ],
    [
        "DEMO-002",
        "4209102",
        "Joinville",
        "Órgão Demonstrativo B",
        "CONV-DEMO-002",
        "[DADO SINTÉTICO] Infraestrutura de dados",
        "850000.00",
        "2026-03-15",
        "2027-03-14",
        "Planejado",
    ],
    [
        "DEMO-001",
        "4205407",
        "Florianópolis",
        "Órgão Demonstrativo A",
        "CONV-DEMO-001",
        "[DADO SINTÉTICO] Registro duplicado intencional",
        "R$ 1.234.567,89",
        "01/02/2026",
        "31/12/2026",
        "Ativo",
    ],
    [
        "DEMO-003",
        "",
        "Blumenau",
        "Órgão Demonstrativo A",
        "CONV-DEMO-003",
        "[DADO SINTÉTICO] Código ausente",
        "125.000,00",
        "15-04-2026",
        "15-10-2026",
        "Ativo",
    ],
    [
        "DEMO-004",
        "42ABC99",
        "Município inválido",
        "Órgão Demonstrativo A",
        "CONV-DEMO-004",
        "[DADO SINTÉTICO] Identificador inválido",
        "25.000,00",
        "01/05/2026",
        "31/05/2026",
        "Concluído",
    ],
    [
        "DEMO-005",
        "4202404",
        "Blumenau",
        "Órgão Demonstrativo B",
        "CONV-DEMO-005",
        "[DADO SINTÉTICO] Valor ausente",
        "",
        "01/06/2026",
        "30/06/2026",
        "Ativo",
    ],
    [
        "DEMO-006",
        "4216602",
        "São José",
        "Órgão Demonstrativo B",
        "CONV-DEMO-006",
        "[DADO SINTÉTICO] Valor negativo",
        "-10.000,00",
        "01/07/2026",
        "31/07/2026",
        "Cancelado",
    ],
    [
        "DEMO-007",
        "4204202",
        "Chapecó",
        "Órgão Demonstrativo C",
        "CONV-DEMO-007",
        "[DADO SINTÉTICO] Data inválida",
        "99.999,99",
        "31/02/2026",
        "31/12/2026",
        "Ativo",
    ],
    [
        "DEMO-008",
        "4208203",
        "Itajaí",
        "Órgão Demonstrativo C",
        "CONV-DEMO-008",
        "[DADO SINTÉTICO] Intervalo de datas inválido",
        "300.000,00",
        "31/12/2026",
        "01/01/2026",
        "Suspenso",
    ],
    [
        "DEMO-009",
        "4205407",
        "  florianopolis  ",
        "Órgão Demonstrativo D",
        "CONV-DEMO-009",
        "[DADO SINTÉTICO] Divergência de preenchimento",
        "1.250,5",
        "10/08/2026",
        "10/09/2026",
        "Concluído",
    ],
    [
        "DEMO-010",
        "4211900",
        "Palhoça",
        "Órgão Demonstrativo D",
        "CONV-DEMO-010",
        '=HYPERLINK("https://example.invalid", "conteúdo perigoso")',
        "50.000,00",
        "01/09/2026",
        "30/09/2026",
        "Ativo",
    ],
    [
        "DEMO-011",
        "4211306",
        "Navegantes",
        "Órgão Demonstrativo E",
        "CONV-DEMO-011",
        "[DADO SINTÉTICO] Situação inválida",
        "75.000,00",
        "01/10/2026",
        "31/10/2026",
        "Em análise desconhecida",
    ],
    [
        "DEMO-012",
        "4202909",
        "Brusque",
        "",
        "CONV-DEMO-012",
        "[DADO SINTÉTICO] Órgão ausente",
        "42.000,00",
        "01/11/2026",
        "30/11/2026",
        "Ativo",
    ],
]


def generate_csv(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.writer(csv_file, delimiter=";")
        writer.writerow(HEADERS)
        writer.writerows(SYNTHETIC_ROWS)


def generate_xlsx(path: Path) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Convenios"
    worksheet.freeze_panes = "A2"
    worksheet.sheet_view.showGridLines = False
    worksheet.append(HEADERS)
    for row in SYNTHETIC_ROWS:
        worksheet.append(row)

    header_fill = PatternFill("solid", fgColor="17365D")
    for cell in worksheet[1]:
        cell.fill = header_fill
        cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in worksheet.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Arial", size=10, color="1F2937")
            cell.alignment = Alignment(vertical="center")

    widths = [20, 14, 24, 27, 21, 52, 19, 16, 16, 18]
    for column_cells, width in zip(worksheet.columns, widths, strict=True):
        worksheet.column_dimensions[column_cells[0].column_letter].width = width
    worksheet.row_dimensions[1].height = 24

    table = Table(displayName="SyntheticAgreementInput", ref="A1:J14")
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    worksheet.add_table(table)
    workbook.save(path)
    workbook.close()


def verify_xlsx(path: Path) -> None:
    workbook = load_workbook(path, read_only=False, data_only=False)
    try:
        worksheet = workbook["Convenios"]
        if worksheet.max_row != 14 or worksheet.max_column != 10:
            raise RuntimeError("Unexpected synthetic workbook dimensions.")
        if worksheet["F12"].data_type != "f":
            raise RuntimeError("Expected formula test case was not preserved.")
        if worksheet.freeze_panes != "A2":
            raise RuntimeError("Synthetic workbook header is not frozen.")
    finally:
        workbook.close()


def main() -> None:
    SAMPLE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    csv_path = SAMPLE_DIRECTORY / "agreements_demo.csv"
    xlsx_path = SAMPLE_DIRECTORY / "agreements_demo.xlsx"
    generate_csv(csv_path)
    generate_xlsx(xlsx_path)
    verify_xlsx(xlsx_path)
    print(f"Generated {csv_path} and {xlsx_path}.")
