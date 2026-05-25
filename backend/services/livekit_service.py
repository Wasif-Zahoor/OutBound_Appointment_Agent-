import json
import logging
import os
from pathlib import Path
from livekit import api

try:
    from core.config import settings
except ImportError:
    from backend.core.config import settings

logger = logging.getLogger("livekit_service")

TRUNK_CONFIG_PATH = Path(__file__).parent.parent / "outbound_trunk.json"
with open(TRUNK_CONFIG_PATH, "r", encoding="utf-8") as f:
    _trunk_config = json.load(f)

OUTBOUND_TRUNK_ID = _trunk_config["trunk_id"]
OUTBOUND_PHONE_NUMBER = _trunk_config["phone_numbers"][0]
OUTBOUND_SIP_URI = settings.livekit_sip_uri  # medical-outbound.pstn.twilio.com
OUTBOUND_SIP_USERNAME = settings.livekit_sip_username
OUTBOUND_SIP_PASSWORD = settings.livekit_sip_password


class LiveKitService:
    """Service for managing LiveKit rooms and outbound SIP calls."""

    def __init__(self):
        self.livekit_url = settings.livekit_url.replace("wss://", "https://")
        self.api_key = settings.livekit_api_key
        self.api_secret = settings.livekit_api_secret

    async def create_room(self, room_name: str, metadata: str = "") -> dict:
        """
        Creates a LiveKit room with optional metadata.
        Metadata is a JSON string containing patient appointment details.
        The agent reads this metadata when it joins the room.
        """
        async with api.LiveKitAPI(self.livekit_url, self.api_key, self.api_secret) as lk:
            room = await lk.room.create_room(
                api.CreateRoomRequest(
                    name=room_name,
                    empty_timeout=300,
                    max_participants=2,
                    metadata=metadata,
                )
            )
        logger.info(f"Created LiveKit room: {room_name}")
        return {"name": room.name, "sid": room.sid}

    async def delete_room(self, room_name: str) -> None:
        async with api.LiveKitAPI(self.livekit_url, self.api_key, self.api_secret) as lk:
            await lk.room.delete_room(api.DeleteRoomRequest(room=room_name))
        logger.info(f"Deleted LiveKit room: {room_name}")

    async def generate_token(self, room_name: str, participant_name: str) -> str:
        """
        Generates a LiveKit JWT access token for a participant.
        """
        token = api.AccessToken(self.api_key, self.api_secret)
        token.with_identity(participant_name)
        token.with_name(participant_name)
        token.with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
            )
        )
        return token.to_jwt()

    async def create_outbound_sip_call(
        self,
        room_name: str,
        patient_phone_number: str,
    ):
        """
        Uses the LiveKit SIP API to place an outbound call.
        LiveKit dials the patient via the outbound SIP trunk (Twilio),
        and when answered, bridges the patient audio into the LiveKit room
        where the AI agent is already waiting.

        This is the correct outbound flow:
          LiveKit SIP API → Outbound Trunk → Twilio → PSTN → Patient phone

        Returns the SIP participant info object.
        """
        logger.info(f"Creating SIP call with:")
        logger.info(f"  trunk_id={OUTBOUND_TRUNK_ID}")
        logger.info(f"  from_number={OUTBOUND_PHONE_NUMBER}")
        logger.info(f"  to_number={patient_phone_number}")
        logger.info(f"  room_name={room_name}")
        logger.info(f"  sip_uri={OUTBOUND_SIP_URI}")
        
        async with api.LiveKitAPI(self.livekit_url, self.api_key, self.api_secret) as lk:
            request = api.CreateSIPParticipantRequest(
                sip_trunk_id=OUTBOUND_TRUNK_ID,
                sip_call_to=patient_phone_number,
                sip_number=OUTBOUND_PHONE_NUMBER,
                room_name=room_name,
                participant_identity=f"patient-{room_name}",
                participant_name="Patient",
                play_ringtone=True,
                hide_phone_number=False,
                trunk=api.SIPOutboundConfig(
                    hostname=OUTBOUND_SIP_URI,
                    auth_username=OUTBOUND_SIP_USERNAME,
                    auth_password=OUTBOUND_SIP_PASSWORD,
                ),
            )
            logger.debug(f"SIP request object: {request}")
            sip_call = await lk.sip.create_sip_participant(request)

        logger.info(
            "Outbound SIP call created: sip_call_id=%s participant_identity=%s phone=***%s room=%s",
            getattr(sip_call, "sip_call_id", "unknown"),
            sip_call.participant_identity,
            patient_phone_number[-4:],
            room_name,
        )
        logger.debug("SIP call response: %s", sip_call)
        return sip_call
