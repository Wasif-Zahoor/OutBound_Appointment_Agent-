# Voice AI Agent — Appointment Reminder

## Overview

A sophisticated automated outbound calling system that uses AI to remind patients of upcoming appointments and confirm attendance. The system leverages LiveKit for real-time audio communication, Twilio for PSTN telephony, and OpenAI's cutting-edge models for speech recognition, natural language understanding, and speech synthesis. Sofia, the AI agent, engages patients in natural conversations to confirm appointments, handle rescheduling requests, and gracefully manage call scenarios.

## Architecture

```
  Browser UI (React/Vite :5173)
       │
       ▼ POST /api/call/initiate
  FastAPI Backend (:5001)
       │                    │
       ▼                    ▼
  LiveKit Cloud        Twilio PSTN
  (create room)        (dial patient)
       │                    │
       └────────────────────┘
              │ SIP Bridge
              ▼
       LiveKit Room
              │
              ▼
       Agent Worker (agent.py)
       ┌──────────────────────┐
       │  Whisper v1  (STT)   │
       │  GPT-4o-mini (LLM)   │
       │ gpt-4o-mini-tts(TTS) │
       └──────────────────────┘
```

### Data Flow

1. **User initiates call** via React UI with patient details
2. **FastAPI backend** creates a LiveKit room and calls Twilio
3. **Twilio** dials the patient's phone number
4. **SIP bridge** connects the PSTN call to the LiveKit room
5. **Agent worker** (Sofia) joins the room and begins conversation
6. **Real-time processing**: Whisper → GPT-4o-mini → TTS pipeline
7. **Call conclusion** and resource cleanup

## Tech Stack

| Component  | Technology               | Reason                                                   |
|------------|--------------------------|----------------------------------------------------------|
| STT        | OpenAI Whisper v1        | Proven accuracy, fast inference, telephony-optimized    |
| LLM        | GPT-4o-mini              | Low latency (critical for real-time), cost-efficient     |
| TTS        | gpt-4o-mini-tts          | Natural voice synthesis, native SDK integration         |
| Telephony  | Twilio                   | Industry-standard PSTN, reliable SIP bridging           |
| Media Mgmt | LiveKit Cloud            | Built-in agent pipeline, VAD, SIP support, real-time    |
| Backend    | FastAPI + Uvicorn        | Async-first, high performance, clean API design         |
| Frontend   | React 18 + Vite          | Component-based, fast HMR, modern dev experience        |
| VAD        | Silero VAD               | Lightweight, offline voice activity detection           |

## Design Decisions

### Why LiveKit Agents?
- **Built-in pipeline**: STT → LLM → TTS orchestration out of the box
- **Voice activity detection**: Automatic pause/resume without manual intervention
- **Participant lifecycle**: Automatic cleanup on disconnect
- **SIP bridge support**: Native PSTN integration via Twilio

### Why Whisper v1?
- Proven accuracy on real-world telephony audio (8kHz, 16kHz)
- Fast inference (< 3 seconds for typical 30-second audio segments)
- Cost-efficient for high-volume deployment
- Handles background noise and accents well

### Why GPT-4o-mini?
- **Latency**: Sub-100ms response time critical for conversational naturalness
- **Capability**: Sufficient reasoning for structured appointment workflows
- **Cost**: 10x cheaper than GPT-4 Turbo, reducing operational expenses
- **Context**: 128K context window handles multi-turn conversations

### Why gpt-4o-mini-tts?
- Natural-sounding voice with "alloy" persona (warm, professional)
- Native integration with livekit-agents SDK
- Consistent voice across calls
- No additional latency overhead

### Why Twilio + SIP?
- **Industry standard**: 99.99% uptime SLA, regulated compliance
- **SIP bridge**: LiveKit natively supports SIP participants
- **Fallback**: SMS/email notifications if call fails
- **Reporting**: Comprehensive CDR (Call Detail Records) for analytics

### Why in-memory call store?
- **Development**: Fast iteration without database setup
- **Demo**: Sufficient for single-user testing
- **Scalability**: Redis/PostgreSQL swap-in for production

## Setup Instructions

### Prerequisites

- **Python**: 3.11 or higher
- **Node.js**: 18 or higher  
- **LiveKit Cloud**: Free tier account from [livekit.io](https://livekit.io)
- **Twilio**: Account with verified phone number and trial credit (or paid)
- **OpenAI API**: Valid API key with GPT-4o-mini and Whisper access

### Step 1: Clone & Set Up Backend

```bash
git clone <your-repo-url> voice-agent
cd voice-agent/backend

# Create virtual environment
python -m venv venv

# Activate (macOS/Linux)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables

```bash
# From voice-agent/ root, update .env
LIVEKIT_URL=wss://your-livekit-url.livekit.cloud  # From LiveKit dashboard
LIVEKIT_API_KEY=<your-api-key>                     # From LiveKit dashboard
LIVEKIT_API_SECRET=<your-api-secret>               # From LiveKit dashboard
OPENAI_API_KEY=<your-openai-key>                   # From OpenAI platform
TWILIO_ACCOUNT_SID=<your-account-sid>              # From Twilio console
TWILIO_AUTH_TOKEN=<your-auth-token>                # From Twilio console
TWILIO_PHONE_NUMBER=+1234567890                    # Your Twilio number
```

**Important:** Obtain your **LiveKit SIP URI** from the LiveKit Cloud dashboard:
1. Navigate to **Settings → SIP**
2. Copy the SIP URI (looks like `sip.livekit.cloud` or similar)
3. Update the `LIVEKIT_SIP_URI` variable in [backend/services/twilio_service.py](backend/services/twilio_service.py)

### Step 3: Set Up Frontend

```bash
cd ../frontend
npm install
```

### Running the System

You need **THREE terminal windows** running simultaneously:

#### Terminal 1: FastAPI Backend Server

```bash
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
uvicorn main:app --host 0.0.0.0 --port 5001 --reload
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:5001
```

#### Terminal 2: LiveKit Agent Worker

```bash
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
python agent.py dev
```

Expected output:
```
Starting LiveKit agent worker...
Waiting for rooms...
```

The agent registers with LiveKit Cloud and listens for incoming rooms.

#### Terminal 3: React Frontend Development Server

```bash
cd frontend
npm run dev
```

Expected output:
```
VITE v5.0.0  ready in 123 ms

➜  Local:   http://localhost:5173/
➜  press h to show help
```

Open **http://localhost:5173** in your browser. You should see the MedCall interface.

## LiveKit Outbound SIP Setup

### Architecture — Outbound Call Flow

  Frontend (React)
       │ POST /call/initiate
       ▼
  FastAPI Backend
       │ create_room(metadata=patient_info)
       ▼
  LiveKit Cloud Room ◄──── Agent Worker (agent.py)
       │                        (auto-dispatched via Dispatch Rule)
       │ create_sip_participant(trunk_id, patient_phone)
       ▼
  LiveKit Outbound SIP Trunk
       │ (configured in outbound_trunk.json)
       ▼
  Twilio PSTN Carrier
       │
       ▼
  Patient's Phone
       │ (patient answers)
       ▼
  Audio bridged back into LiveKit Room
       │
       ▼
  Sofia (AI Agent) speaks with patient

### Setting up the Outbound SIP Trunk in LiveKit Cloud:

Step 1 — Create Outbound SIP Trunk:
  - Go to LiveKit Cloud Dashboard → SIP → Outbound Trunks
  - Click "Create Trunk"
  - Name: "Greenfield Medical Clinic Outbound"
  - Add your Twilio SIP credentials:
      SIP Server: your Twilio SIP domain
      (from Twilio Console → Elastic SIP Trunking)
  - Add phone number: +17473265258
  - Save and copy the Trunk ID (format: ST_xxxxxxxxxxxxxxxxxx)
  - Paste the Trunk ID into backend/outbound_trunk.json → trunk_id

Step 2 — Create Dispatch Rule:
  - Go to LiveKit Cloud Dashboard → Agent Dispatch
  - Click "Create Dispatch Rule"
  - Rule type: "Room Name Prefix"
  - Prefix: "appointment-"
  - This tells LiveKit to auto-dispatch your agent worker
    into any room whose name starts with "appointment-"
  - Your agent.py must be running for dispatch to work

Step 3 — Update outbound_trunk.json:
  {
    "trunk_id": "ST_xxxxxxxxxxxxxxxxxx",   ← paste your trunk ID here
    "phone_numbers": ["+17473265258"]
  }

Step 4 — Run the system (3 terminals):

  Terminal 1 — FastAPI:
    cd backend && uvicorn main:app --host 0.0.0.0 --port 5001 --reload

  Terminal 2 — Agent worker:
    cd backend && python agent.py dev

  Terminal 3 — React frontend:
    cd frontend && npm run dev

### outbound_trunk.json is in .gitignore
Never commit this file — it contains your trunk ID.

## Conversation Flow

```
Call initiated (Twilio dials patient)
       │
       ▼
Patient answers
       │
       ▼
Sofia greets: "Hello, may I speak with [Name]?
This is Sofia calling from Greenfield Medical Clinic 
regarding your appointment..."
       │
       ├──► "Yes / Confirm" 
       │         ↓
       │    "Thank you! Please arrive 10 mins early."
       │         ↓
       │    Call ended successfully
       │
       ├──► "I want to reschedule"
       │         ↓
       │    "No problem! Please call (555) 123-4567"
       │         ↓
       │    Call ended
       │
       ├──► "Cancel appointment"
       │         ↓
       │    "Understood. You can rebook at greenfield-medical.com"
       │         ↓
       │    Call ended
       │
       ├──► No answer (20 seconds)
       │         ↓
       │    Voicemail: "Sofia from Greenfield Medical...
       │    Please call (555) 123-4567 to confirm."
       │         ↓
       │    Call ended
       │
       └──► Unclear response
             ↓
        "Could you please clarify?"
             ↓
        If still unclear → Offer human transfer
             ↓
        Call ended
```

## API Reference

### Endpoints

| Method | Endpoint                  | Description                          |
|--------|---------------------------|--------------------------------------|
| POST   | `/call/initiate`          | Start an outbound reminder call      |
| GET    | `/call/status/{call_id}`  | Get real-time call status            |
| GET    | `/call/scenarios`         | List available scenarios             |
| DELETE | `/call/{call_id}`         | End call and clean up resources      |
| GET    | `/health`                 | Health check                         |
| GET    | `/`                       | Root / status endpoint               |

### POST /call/initiate

**Request:**
```json
{
  "phone_number": "+12125551234",
  "patient_name": "John Doe",
  "doctor_name": "Dr. Sarah Johnson",
  "appointment_date": "2024-06-15",
  "appointment_time": "14:30",
  "clinic_name": "Greenfield Medical Clinic",
  "scenario": "appointment_reminder"
}
```

**Response (201 Created):**
```json
{
  "call_id": "call-a1b2c3d4e5f6",
  "room_name": "appointment-xyz789",
  "status": "queued",
  "message": "Call initiated. Dialing patient..."
}
```

### GET /call/status/{call_id}

**Response:**
```json
{
  "call_id": "call-a1b2c3d4e5f6",
  "room_name": "appointment-xyz789",
  "status": "in-progress",
  "message": "Call status: in-progress"
}
```

**Status values:**
- `queued`: Initial state, preparing to dial
- `ringing`: Phone is ringing at patient's end
- `in-progress`: Patient answered, conversation active
- `completed`: Call ended normally
- `failed`: Call failed (no answer after max attempts, etc.)
- `no-answer`: Patient didn't pick up
- `busy`: Line was busy

### GET /call/scenarios

**Response:**
```json
[
  {
    "id": "appointment_reminder",
    "label": "Appointment Reminder",
    "description": "Reminds patient of upcoming appointment and confirms attendance"
  }
]
```

### DELETE /call/{call_id}

**Response:**
```json
{
  "message": "Call ended successfully",
  "call_id": "call-a1b2c3d4e5f6"
}
```

Ends the Twilio call, deletes the LiveKit room, and cleans up resources.

## Error Handling

### HTTP Status Codes

- **200 OK**: Successful request
- **422 Unprocessable Entity**: Invalid phone number format or validation failure
- **404 Not Found**: Call ID does not exist
- **500 Internal Server Error**: Twilio/LiveKit service error, with descriptive message

### Example Error Response

```json
{
  "detail": "Invalid phone number format. Use E.164 format (e.g., +12125551234)"
}
```

## Logging & Monitoring

All backend events are logged with Python's logging module:

```
2024-06-15 14:23:45 - backend.routers.call - INFO - Call initiated: call-a1b2c3d4e5f6 | Room: appointment-xyz789 | Patient: John Doe | Twilio SID: CA1234567890abcdef
```

**Key events logged:**
- Call initiation (phone number masked: last 4 digits only)
- LiveKit room creation/deletion
- Agent dispatch to room
- Call status changes
- All errors with full traceback

Check the terminal output where you ran `uvicorn main:app`.

## Production Deployment Checklist

- [ ] Replace in-memory call store with Redis or PostgreSQL
- [ ] Set `reload=False` in uvicorn for production
- [ ] Use environment-specific `.env` files (dev, staging, prod)
- [ ] Enable HTTPS for all frontend-backend communication
- [ ] Restrict CORS origins to your domain only
- [ ] Set up monitoring and alerting for call failures
- [ ] Implement rate limiting on `/call/initiate` endpoint
- [ ] Add database migrations and backup strategy
- [ ] Enable comprehensive logging to a log aggregation service (e.g., Datadog, ELK)
- [ ] Test failover scenarios (LiveKit down, Twilio down, network latency)
- [ ] Implement graceful shutdown handlers for agent worker

## Troubleshooting

### "Connection refused" when calling /api/...

Ensure the FastAPI backend is running on port 5001. Check:
```bash
# Terminal 1
uvicorn main:app --host 0.0.0.0 --port 5001
```

### Agent not receiving calls

1. Verify LiveKit room was created: check backend logs
2. Confirm agent is running: `python agent.py dev` should show "Waiting for rooms..."
3. Check LIVEKIT_SIP_URI is correctly configured in [backend/services/twilio_service.py#L8](backend/services/twilio_service.py#L8)
4. Verify SIP is enabled in LiveKit Cloud dashboard

### "Failed to authenticate" error from Twilio

Check:
- `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN` are correct
- Account has sufficient credit
- Phone number is in E.164 format (e.g., `+12125551234`)

### OpenAI API key errors

Verify:
- `OPENAI_API_KEY` is set and valid
- Account has sufficient credits
- Models `gpt-4o-mini`, `whisper-1`, `gpt-4o-mini-tts` are available in your region

## Development Notes

### Adding New Scenarios

To add a new call scenario:

1. Update [backend/routers/call.py#L139](backend/routers/call.py#L139) `get_scenarios()`:
   ```python
   scenarios = [
       {"id": "appointment_reminder", ...},
       {"id": "new_scenario", "label": "New Scenario", "description": "..."},
   ]
   ```

2. Update [backend/agent.py#L11](backend/agent.py#L11) system prompt to handle the new scenario

3. Frontend automatically picks up new scenarios via API

### Customizing Sofia's Voice

Edit [backend/agent.py#L37](backend/agent.py#L37):
```python
tts = openai.TTS(model="gpt-4o-mini-tts", voice="fable")  # Other voices: onyx, echo, shimmer
```

Available voices: `alloy`, `echo`, `fable`, `onyx`, `shimmer`

## License

MIT License. See LICENSE file for details.

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review backend logs (terminal 1)
3. Review agent logs (terminal 2)
4. Check browser console (terminal 3)
5. Consult [LiveKit Docs](https://docs.livekit.io), [Twilio Docs](https://www.twilio.com/docs), [OpenAI Docs](https://platform.openai.com/docs)
