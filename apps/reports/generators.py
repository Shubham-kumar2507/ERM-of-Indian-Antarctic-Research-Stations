"""Report generators for PDF, Excel (.xlsx), CSV, and JSON exports."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from typing import Any
from xml.sax.saxutils import escape

from django.utils import timezone


def _build_minimal_pdf(
    title: str, subtitle: str, headers: list[str], rows: list[list[str]]
) -> bytes:
    """Pure-Python fallback PDF builder when reportlab is unavailable."""
    lines = [title, subtitle, "-" * 72]
    if headers:
        lines.append(" | ".join(headers))
        lines.append("-" * 72)
    for row in rows[:60]:
        lines.append(" | ".join(str(cell)[:32] for cell in row))

    text_ops = ["BT", "/F1 10 Tf", "40 770 Td", "14 TL"]
    for idx, line in enumerate(lines):
        clean = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if idx == 0:
            text_ops.append(f"({clean}) Tj")
        else:
            text_ops.append(f"T* ({clean}) Tj")
    text_ops.append("ET")
    stream_bytes = "\n".join(text_ops).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii")
        + stream_bytes
        + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Courier >> endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(out)


def _build_minimal_xlsx(
    sheet_name: str, headers: list[str], rows: list[list[Any]]
) -> bytes:
    """Pure-Python OpenXML (.xlsx) fallback when openpyxl is unavailable."""
    buf = io.BytesIO()
    all_rows = [headers] + rows if headers else rows

    def col_letter(idx: int) -> str:
        res = ""
        n = idx + 1
        while n:
            n, rem = divmod(n - 1, 26)
            res = chr(65 + rem) + res
        return res

    sheet_rows = []
    for r_idx, row in enumerate(all_rows, start=1):
        cells = []
        for c_idx, val in enumerate(row):
            ref = f"{col_letter(c_idx)}{r_idx}"
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                cells.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                txt = escape(str(val if val is not None else ""))
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{txt}</t></is></c>')
        sheet_rows.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(sheet_rows)}</sheetData></worksheet>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{escape(sheet_name[:31])}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


class ReportGenerator:
    """Collect domain records and generate PDF, Excel, CSV, or JSON report bytes."""

    @staticmethod
    def collect_data(
        report_type: str, station=None
    ) -> tuple[list[str], list[list[Any]]]:
        """Gather structured tabular rows for the requested report type."""
        if report_type == "inventory_status":
            from apps.inventory.models import InventoryItem

            qs = InventoryItem.objects.select_related("station", "category")
            if station:
                qs = qs.filter(station=station)
            headers = [
                "Station",
                "SKU",
                "Item",
                "Category",
                "Qty",
                "Min Qty",
                "Unit",
                "Expiry",
            ]
            rows = [
                [
                    i.station.code,
                    i.sku,
                    i.name,
                    i.category.name,
                    float(i.current_quantity),
                    float(i.minimum_quantity),
                    i.unit,
                    str(i.expiry_date or "N/A"),
                ]
                for i in qs
            ]
            return headers, rows

        if report_type == "personnel_roster":
            from apps.personnel.models import ExpeditionMember

            qs = ExpeditionMember.objects.select_related("station", "user")
            if station:
                qs = qs.filter(station=station)
            headers = [
                "Station",
                "Name",
                "Team",
                "Designation",
                "Department",
                "Present",
                "Handover",
            ]
            rows = [
                [
                    m.station.code,
                    m.user.get_full_name() or m.user.username,
                    m.team_type,
                    m.designation,
                    m.department,
                    "Yes" if m.is_currently_present else "No",
                    m.handover_status,
                ]
                for m in qs
            ]
            return headers, rows

        if report_type == "maintenance_summary":
            from apps.maintenance.models import WorkOrder

            qs = WorkOrder.objects.select_related("station", "asset")
            if station:
                qs = qs.filter(station=station)
            headers = [
                "Station",
                "Asset",
                "Title",
                "Type",
                "Priority",
                "Status",
                "Scheduled",
            ]
            rows = [
                [
                    w.station.code,
                    w.asset.asset_tag,
                    w.title,
                    w.work_type,
                    w.priority,
                    w.status,
                    w.scheduled_date.strftime("%Y-%m-%d"),
                ]
                for w in qs
            ]
            return headers, rows

        if report_type == "environmental_compliance":
            from apps.environmental.models import WasteRecord

            qs = WasteRecord.objects.select_related("station")
            if station:
                qs = qs.filter(station=station)
            headers = [
                "Station",
                "Waste Type",
                "Quantity",
                "Unit",
                "Disposal Method",
                "Date",
            ]
            rows = [
                [
                    w.station.code,
                    w.get_waste_type_display(),
                    float(w.quantity),
                    w.unit,
                    w.get_disposal_method_display(),
                    w.generated_date.strftime("%Y-%m-%d"),
                ]
                for w in qs
            ]
            return headers, rows

        if report_type == "safety_incidents":
            from apps.safety.models import SOSAlert

            qs = SOSAlert.objects.select_related("station", "triggered_by")
            if station:
                qs = qs.filter(station=station)
            headers = [
                "Station",
                "Type",
                "Status",
                "Triggered By",
                "Location",
                "Created",
            ]
            rows = [
                [
                    s.station.code,
                    s.alert_type,
                    s.status,
                    s.triggered_by.username,
                    s.location_description,
                    s.created_at.strftime("%Y-%m-%d %H:%M"),
                ]
                for s in qs
            ]
            return headers, rows

        if report_type == "research_summary":
            from apps.research.models import ResearchProject

            qs = ResearchProject.objects.select_related(
                "station", "principal_investigator"
            )
            if station:
                qs = qs.filter(station=station)
            headers = ["Station", "Title", "Discipline", "PI", "Status", "Permit"]
            rows = [
                [
                    p.station.code,
                    p.title,
                    p.discipline,
                    p.principal_investigator.username,
                    p.status,
                    p.permit_number or "Pending",
                ]
                for p in qs
            ]
            return headers, rows

        # Default: station_status / telemetry_summary / fuel_forecast
        from apps.telemetry.models import Sensor

        qs = Sensor.objects.filter(is_active=True).select_related("station")
        if station:
            qs = qs.filter(station=station)
        headers = [
            "Station",
            "Sensor Code",
            "Name",
            "Type",
            "Latest Value",
            "Unit",
            "Timestamp",
        ]
        rows = []
        for s in qs:
            latest = s.readings.order_by("-timestamp").first()
            rows.append(
                [
                    s.station.code,
                    s.code,
                    s.name,
                    s.sensor_type,
                    latest.value if latest else "N/A",
                    s.unit,
                    latest.timestamp.strftime("%Y-%m-%d %H:%M") if latest else "N/A",
                ]
            )
        return headers, rows

    @classmethod
    def generate_pdf(
        cls, report_type: str, station=None, title: str | None = None
    ) -> bytes:
        headers, rows = cls.collect_data(report_type, station=station)
        doc_title = title or f"AntarcticaMS — {report_type.replace('_', ' ').title()}"
        subtitle = (
            f"Station: {station.name if station else 'All Stations'} | "
            f"Generated UTC: {timezone.now():%Y-%m-%d %H:%M}"
        )
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )

            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
            styles = getSampleStyleSheet()
            story = [
                Paragraph(doc_title, styles["Title"]),
                Paragraph(subtitle, styles["Normal"]),
                Spacer(1, 14),
            ]
            table_data = [headers] + [[str(c) for c in r] for r in rows]
            if not rows:
                table_data.append(["No records available"] + [""] * (len(headers) - 1))
            table = Table(table_data, repeatRows=1)
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#050B18")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#00E5FF")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#F1F5F9")],
                        ),
                    ]
                )
            )
            story.append(table)
            doc.build(story)
            return buf.getvalue()
        except ImportError:
            return _build_minimal_pdf(
                doc_title, subtitle, headers, [[str(c) for c in r] for r in rows]
            )

    @classmethod
    def generate_excel(
        cls, report_type: str, station=None, title: str | None = None
    ) -> bytes:
        headers, rows = cls.collect_data(report_type, station=station)
        sheet_title = (title or report_type)[:31]
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = sheet_title
            ws.append(headers)
            header_fill = PatternFill(
                start_color="050B18", end_color="050B18", fill_type="solid"
            )
            header_font = Font(bold=True, color="00E5FF")
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
            for row in rows:
                ws.append(row)
            for col in ws.columns:
                max_len = max((len(str(c.value or "")) for c in col), default=10)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 42)
            buf = io.BytesIO()
            wb.save(buf)
            return buf.getvalue()
        except ImportError:
            return _build_minimal_xlsx(sheet_title, headers, rows)

    @classmethod
    def generate_csv(cls, report_type: str, station=None) -> bytes:
        headers, rows = cls.collect_data(report_type, station=station)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)
        return buf.getvalue().encode("utf-8")

    @classmethod
    def generate_json(cls, report_type: str, station=None) -> bytes:
        headers, rows = cls.collect_data(report_type, station=station)
        payload = {
            "report_type": report_type,
            "station": station.code if station else "all",
            "generated_at": timezone.now().isoformat(),
            "columns": headers,
            "rows": [dict(zip(headers, row, strict=False)) for row in rows],
        }
        return json.dumps(payload, indent=2, default=str).encode("utf-8")
