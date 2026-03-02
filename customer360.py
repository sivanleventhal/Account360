import os
import uuid
import pandas as pd
from datetime import datetime
from docx import Document
from docx.shared import Inches
import matplotlib.pyplot as plt


def generate_customer360_option_a(
    excel_path: str,
    user_input: str,
    executive_gm: str = "",
    output_root: str = "/tmp/output"
):
    """
    Minimal Customer 360 generator.
    Returns small JSON to avoid Copilot token overflow.
    """

    today = datetime.utcnow().strftime("%Y-%m-%d")
    request_id = str(uuid.uuid4())

    # Ensure output folder exists
    os.makedirs(output_root, exist_ok=True)

    # Load Excel
    if not os.path.exists(excel_path):
        raise Exception(f"Excel file not found at {excel_path}")

    xls = pd.ExcelFile(excel_path, engine="openpyxl")
    acc_df = pd.read_excel(xls, "Account")
    asset_df = pd.read_excel(xls, "Asset")
    opp_df = pd.read_excel(xls, "Opportunity")
    case_df = pd.read_excel(xls, "Case")

    # Resolve account (simple exact + partial match)
    acc_match = acc_df[
        acc_df["Name"].astype(str).str.lower().str.contains(user_input.lower(), na=False)
    ]

    if acc_match.empty:
        raise Exception(f"No account found matching '{user_input}'")

    acc_row = acc_match.iloc[0]
    account_id = str(acc_row["AccountId"])
    account_name = str(acc_row["Name"])

    # Filter related data
    asset_acc = asset_df[asset_df["AccountId"].astype(str) == account_id]
    opp_acc = opp_df[opp_df["AccountId"].astype(str) == account_id]
    case_acc = case_df[case_df["AccountId"].astype(str) == account_id]

    # Compute simple summary numbers only
    systems_count = len(asset_acc)
    opp_count = len(opp_acc)
    cases_count = len(case_acc)

    # Generate Word report
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    report_filename = f"Customer360_{account_name.replace(' ', '_')}_{timestamp}.docx"
    report_path = os.path.join(output_root, report_filename)

    doc = Document()
    doc.add_heading("Customer 360", level=0)
    doc.add_paragraph(f"Account: {account_name}")
    doc.add_paragraph(f"Executive GM: {executive_gm if executive_gm else 'N/A'}")
    doc.add_paragraph(f"Generated on: {today}")

    doc.add_heading("Summary", level=1)
    doc.add_paragraph(f"Systems: {systems_count}")
    doc.add_paragraph(f"Opportunities: {opp_count}")
    doc.add_paragraph(f"Cases: {cases_count}")

    doc.save(report_path)

    # Return minimal JSON response
    return {
        "request_id": request_id,
        "status": "finished",
        "resolved_account": {
            "AccountId": account_id,
            "AccountName": account_name
        },
        "counts": {
            "systems": systems_count,
            "opportunities": opp_count,
            "cases": cases_count
        },
        "report_path": report_path
    }
