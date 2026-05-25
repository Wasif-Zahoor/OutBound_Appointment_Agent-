import asyncio
import json
import logging
from dotenv import load_dotenv

load_dotenv()

from livekit.agents import (
    AutoSubscribe,
    JobContext,
    JobProcess,
    WorkerOptions,
    cli,
    llm,
)
from livekit.agents.voice import Agent, AgentSession
from livekit.plugins import openai, silero

try:
    from prompt import get_system_prompt
except ImportError:
    from prompt import get_system_prompt

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("agent")


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()
    logger.info("VAD model preloaded")


async def entrypoint(ctx: JobContext):
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    logger.info(f"Agent connected to room: {ctx.room.name}")

    metadata = json.loads(ctx.room.metadata or "{}")
    patient_name = metadata.get("patient_name", "there")
    doctor_name = metadata.get("doctor_name", "your doctor")
    appointment_date = metadata.get("appointment_date", "your scheduled date")
    appointment_time = metadata.get("appointment_time", "your scheduled time")
    logger.info(
        f"Patient: {patient_name}, Doctor: {doctor_name}, "
        f"Date: {appointment_date}, Time: {appointment_time}"
    )

    formatted_prompt = get_system_prompt(
        patient_name=patient_name,
        doctor_name=doctor_name,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
    )

    initial_ctx = llm.ChatContext.empty()
    initial_ctx.add_message(role="system", content=formatted_prompt)

    assistant = Agent(
        instructions=formatted_prompt,
        chat_ctx=initial_ctx,
    )

    session = AgentSession(
        stt=openai.STT(model="whisper-1"),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(model="gpt-4o-mini-tts", voice="alloy"),
        vad=ctx.proc.userdata["vad"],
    )

    await session.start(assistant, room=ctx.room)
    logger.info("VoiceAssistant started — Sofia is ready")

    patient_joined = False
    participants = getattr(ctx.room, "participants", [])
    if isinstance(participants, dict):
        participants = participants.values()

    for _ in range(30):
        for participant in participants:
            if getattr(participant, "identity", "").startswith("patient-"):
                patient_joined = True
                break

        if patient_joined:
            break

        await asyncio.sleep(1)
        participants = getattr(ctx.room, "participants", [])
        if isinstance(participants, dict):
            participants = participants.values()

    if not patient_joined:
        logger.warning("No patient participant joined within 30 seconds")
        return

    await asyncio.sleep(1)
    opening = (
        f"Hello, may I please speak with {patient_name}? "
        f"This is Sofia calling from Greenfield Medical Clinic "
        f"regarding your upcoming appointment with {doctor_name} "
        f"on {appointment_date} at {appointment_time}."
    )
    session.say(opening, allow_interruptions=True)
    logger.info("Opening line delivered")

    await asyncio.sleep(300)
    logger.info("Call timeout reached — agent exiting")


if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
    )
