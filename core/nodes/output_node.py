"""Output node - handles email and Excel output operations."""

import logging
from typing import Dict, Any
from langchain_core.messages import AIMessage

from ..graph_state import GraphState

# Import tools - use relative imports from project root
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tools.email_tool import SendEmailTool, ComposeEmailTool
from tools.excel_tool import CreateExcelTool, CreateExcelFromDictTool, ReadExcelTool

logger = logging.getLogger(__name__)

# Initialize tools
send_email_tool = SendEmailTool()
compose_email_tool = ComposeEmailTool()
create_excel_tool = CreateExcelTool()


def output_node(state: GraphState) -> GraphState:
    """Output node - handles email and Excel output operations.

    This node processes email sending and Excel file creation requests.

    Args:
        state: Current graph state with output_params

    Returns:
        Updated graph state with output_result
    """
    output_params = state.get("output_params", {})

    if not output_params:
        return {
            **state,
            "output_result": "Error: No output parameters provided",
            "next_action": "end"
        }

    output_type = output_params.get("type")
    result = ""

    try:
        if output_type == "excel":
            # Create Excel file
            filename = output_params.get("filename", "report.xlsx")
            data = output_params.get("data", [])
            sheet_name = output_params.get("sheet_name", "Sheet1")

            result = create_excel_tool._run(
                filename=filename,
                data=data,
                sheet_name=sheet_name,
                auto_format=True
            )

            # Store the filepath for potential email attachment
            if "created successfully" in result:
                state["_excel_filepath"] = result.split(": ")[1].split("\n")[0]

        elif output_type == "email":
            # Send email
            to = output_params.get("to")
            subject = output_params.get("subject", "Report from Emily")
            body = output_params.get("body", "")
            attachments = output_params.get("attachments", [])

            # Check if we should attach the recently created excel file
            if output_params.get("attach_excel") and state.get("_excel_filepath"):
                attachments.append(state["_excel_filepath"])

            result = send_email_tool._run(
                to=to,
                subject=subject,
                body=body,
                attachments=attachments if attachments else None
            )

        elif output_type == "email_with_excel":
            # Combined operation: Create Excel and send email with it attached
            excel_params = output_params.get("excel", {})
            email_params = output_params.get("email", {})

            # First create the Excel file
            filename = excel_params.get("filename", "report.xlsx")
            data = excel_params.get("data", [])
            sheet_name = excel_params.get("sheet_name", "Sheet1")

            excel_result = create_excel_tool._run(
                filename=filename,
                data=data,
                sheet_name=sheet_name,
                auto_format=True
            )

            if "Error" in excel_result:
                result = excel_result
            else:
                # Extract filepath and send email with attachment
                filepath = excel_result.split(": ")[1].split("\n")[0]

                email_result = send_email_tool._run(
                    to=email_params.get("to"),
                    subject=email_params.get("subject", "Report from Emily"),
                    body=email_params.get("body", "Please find the attached report."),
                    attachments=[filepath]
                )

                result = f"{excel_result}\n\n{email_result}"

        elif output_type == "compose":
            # Just compose without sending
            result = compose_email_tool._run(
                to=output_params.get("to", ""),
                subject=output_params.get("subject", ""),
                body=output_params.get("body", "")
            )

        else:
            result = f"Unknown output type: {output_type}"

    except Exception as e:
        logger.error(f"Error in output_node: {e}")
        result = f"Error processing output: {str(e)}"

    # Create response message
    response_message = AIMessage(content=result)

    return {
        **state,
        "messages": state["messages"] + [response_message],
        "output_result": result,
        "final_response": result,
        "next_action": "end"
    }
