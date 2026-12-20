"""Tool: today's date."""

import datetime

from strands import tool


@tool
def get_current_date() -> dict:
    """Return today's date on this computer.

    Takes NO input. Call it when the user asks for today's date or day.
    """
    today = datetime.date.today()
    return {"date": today.isoformat(), "weekday": today.strftime("%A")}
