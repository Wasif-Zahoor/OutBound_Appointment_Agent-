import logging
from twilio.rest import Client

try:
    from core.config import settings
except ImportError:
    from backend.core.config import settings

logger = logging.getLogger("twilio_service")


class TwilioService:
    """Service for managing Twilio call status and lifecycle."""

    def __init__(self):
        self.client = Client(
            settings.twilio_account_sid,
            settings.twilio_auth_token,
        )
        self.from_number = settings.twilio_phone_number

    def get_call_status(self, call_sid: str) -> str:
        """
        Fetches the current status of a call from Twilio.
        Used for polling call state from the frontend.
        Possible statuses: queued, ringing, in-progress,
                           completed, busy, failed, no-answer
        """
        try:
            call = self.client.calls(call_sid).fetch()
            logger.info(f"Fetched Twilio status for {call_sid}: {call.status}")
            return call.status
        except Exception as e:
            logger.error(f"Failed to fetch call status: {e}")
            return "unknown"

    def end_call(self, call_sid: str) -> bool:
        """
        Hangs up an active call by updating its status to completed.
        """
        try:
            self.client.calls(call_sid).update(status="completed")
            logger.info(f"Call {call_sid} ended successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to end call {call_sid}: {e}")
            return False

    def get_call_details(self, call_sid: str) -> dict:
        """
        Returns full call details from Twilio including
        duration, start time, end time, and status.
        """
        try:
            call = self.client.calls(call_sid).fetch()
            return {
                "sid": call.sid,
                "status": call.status,
                "duration": call.duration,
                "start_time": str(call.start_time),
                "end_time": str(call.end_time),
                "from": call.from_,
                "to": call.to,
            }
        except Exception as e:
            logger.error(f"Failed to fetch call details: {e}")
            return {}
