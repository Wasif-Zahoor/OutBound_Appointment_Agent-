import json
import logging
import re
from uuid import uuid4
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

try:
    from backend.services.livekit_service import LiveKitService
    from backend.services.twilio_service import TwilioService
except ImportError:
    from services.livekit_service import LiveKitService
    from services.twilio_service import TwilioService

logger = logging.getLogger("call_router")

call_store: dict[str, dict] = {}

livekit_service = LiveKitService()
twilio_service = TwilioService()

router = APIRouter(prefix="/call", tags=["calls"])


class InitiateCallRequest(BaseModel):
    phone_number: str
    scenario: str = "appointment_reminder"
    patient_name: str
    appointment_date: str
    appointment_time: str
    doctor_name: str
    clinic_name: str = "Greenfield Medical Clinic"


class CallResponse(BaseModel):
    call_id: str
    room_name: str
    status: str
    message: str


class ScenarioModel(BaseModel):
    id: str
    label: str
    description: str


@router.post("/initiate", response_model=CallResponse)
async def initiate_call(request: InitiateCallRequest) -> CallResponse:
    """
    Initiates an outbound appointment reminder call.

    Flow:
      1. Validate phone number format (must start with +)
      2. Generate unique room name
      3. Build metadata JSON with patient details
      4. Create LiveKit room with metadata
      5. Call livekit_service.create_outbound_sip_call()
      6. Store call info in call_store
      7. Return CallResponse
    """
    phone_regex = r"^\+[1-9]\d{9,14}$"
    if not re.match(phone_regex, request.phone_number):
        logger.warning(f"Invalid phone number format: {request.phone_number}")
        raise HTTPException(
            status_code=422,
            detail="Invalid phone number format. Use E.164 format (e.g., +12125551234)",
        )

    call_id = f"call-{uuid4().hex[:8]}"
    room_name = f"appointment-{uuid4().hex[:8]}"

    metadata = json.dumps(
        {
            "patient_name": request.patient_name,
            "doctor_name": request.doctor_name,
            "appointment_date": request.appointment_date,
            "appointment_time": request.appointment_time,
        }
    )

    try:
        logger.info(f"Creating LiveKit room: {room_name}")
        await livekit_service.create_room(room_name, metadata=metadata)

        sip_call = await livekit_service.create_outbound_sip_call(
            room_name=room_name,
            patient_phone_number=request.phone_number,
        )

        call_store[call_id] = {
            "room_name": room_name,
            "sip_participant_identity": sip_call.participant_identity,
            "sip_call_id": getattr(sip_call, "sip_call_id", None),
            "status": "ringing",
            "scenario": request.scenario,
            "patient_name": request.patient_name,
            "doctor_name": request.doctor_name,
            "appointment_date": request.appointment_date,
            "appointment_time": request.appointment_time,
            "clinic_name": request.clinic_name,
        }

        logger.info(
            f"Call initiated: {call_id} | Room: {room_name} | "
            f"Patient: {request.patient_name} | Participant: {sip_call.participant_identity} | "
            f"SIP call ID: {getattr(sip_call, 'sip_call_id', 'unknown')}"
        )

        return CallResponse(
            call_id=call_id,
            room_name=room_name,
            status="ringing",
            message="Outbound call initiated to patient",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to initiate outbound call: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to initiate call: {str(e)}")


@router.get("/status/{call_id}", response_model=CallResponse)
async def get_call_status(call_id: str) -> CallResponse:
    if call_id not in call_store:
        logger.warning(f"Call not found: {call_id}")
        raise HTTPException(status_code=404, detail="Call not found")

    call_data = call_store[call_id]
    status = call_data.get("status", "unknown")

    return CallResponse(
        call_id=call_id,
        room_name=call_data["room_name"],
        status=status,
        message=f"Call status: {status}",
    )


@router.get("/scenarios", response_model=list[ScenarioModel])
async def get_scenarios() -> list[ScenarioModel]:
    scenarios = [
        {
            "id": "appointment_reminder",
            "label": "Appointment Reminder",
            "description": "Reminds patient of upcoming appointment and confirms attendance",
        }
    ]
    logger.info("Fetched scenarios list")
    return scenarios


@router.delete("/{call_id}")
async def end_call(call_id: str):
    if call_id not in call_store:
        logger.warning(f"Call not found for deletion: {call_id}")
        raise HTTPException(status_code=404, detail="Call not found")

    room_name = call_store[call_id]["room_name"]

    try:
        await livekit_service.delete_room(room_name)
        logger.info(f"Deleted LiveKit room: {room_name}")
    except Exception as e:
        logger.error(f"Failed to delete LiveKit room {room_name}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to delete room: {str(e)}")

    del call_store[call_id]
    logger.info(f"Call ended and room deleted: {call_id}")

    return {"message": "Call ended and room deleted"}


@router.patch("/{call_id}/status")
async def update_call_status(call_id: str, request: Request):
    if call_id not in call_store:
        logger.warning(f"Call not found for status update: {call_id}")
        raise HTTPException(status_code=404, detail="Call not found")

    payload = await request.json()
    status = payload.get("status")
    if not status:
        return PlainTextResponse("Status is required", status_code=422)

    call_store[call_id]["status"] = status
    logger.info(f"Updated call status for {call_id} to {status}")
    return {"message": "Status updated", "status": status}
