import logging
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, status
from sqlalchemy.orm import Session

from app.database.db import get_db, session_scope
from app.database.models import CallRecord
from app.services.live_session import GeminiLiveEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="FitNova Real-Time Conversational AI Engine", version="1.0.0")
live_engine = GeminiLiveEngine()

@app.websocket("/api/v1/live-chat")
async def live_audio_chat_endpoint(websocket: WebSocket, db: Session = Depends(get_db)):
    """
    Handles real-time, low-latency audio conversations using persistent WebSockets.
    Incoming data is expected as raw binary PCM audio bytes (16kHz, 16-bit mono).
    """
    await websocket.accept()
    logger.info("Client connected to real-time live chat channel.")

    # Initialize list arrays to accumulate conversation traces for database persistence
    captured_transcript_turns = []
    
    try:
        # Establish connection loop context to Gemini Live API
        async with live_engine.client.aio.live.connect(
            model=live_engine.model_name, 
            config=live_engine.get_live_config() # Configuration defined in service engine
        ) as gemini_session:

            async def receive_from_client():
                """Listens for raw audio chunks from client app and forwards them to Gemini."""
                try:
                    while True:
                        data = await websocket.receive_bytes()
                        # Forward raw audio bytes chunks downstream immediately
                        await gemini_session.send(input={"data": data, "mime_type": "audio/pcm"})
                except WebSocketDisconnect:
                    logger.info("Client initiated normal WebSocket teardown sequence.")
                except Exception as err:
                    logger.error(f"Error receiving binary from client stream: {str(err)}")

            async def send_to_client():
                """Listens for AI audio streaming responses from Gemini and pipes them to the client."""
                try:
                    async for response in gemini_session.receive():
                        # Extract server content media chunks
                        server_content = response.server_content
                        if server_content is not None:
                            model_turn = server_content.model_turn
                            if model_turn is not None:
                                for part in model_turn.parts:
                                    # Forward binary audio data chunk back to the client speaker output
                                    if part.inline_data is not None:
                                        await websocket.send_bytes(part.inline_data.data)
                                    
                                    # Accumulate historical text tracking traces simultaneously
                                    if part.text is not None:
                                        captured_transcript_turns.append({
                                            "speaker": "ai_assistant",
                                            "text": part.text
                                        })
                except Exception as err:
                    logger.error(f"Error relaying Gemini response back to client: {str(err)}")

            # Execute bidirectional streaming concurrently using asyncio tasks
            await asyncio.gather(receive_from_client(), send_to_client())

    except Exception as fatal_err:
        logger.critical(f"Fatal connection error in Live Chat session lifecycle: {str(fatal_err)}")
    
    finally:
        # Save session logs to PostgreSQL once the live connection ends
        if captured_transcript_turns:
            await save_session_audit_log(captured_transcript_turns)
        await websocket.close()

async def save_session_audit_log(transcript: list):
    """
    Saves the session history to the PostgreSQL database using a clean connection scope.
    """
    try:
        with session_scope() as db:
            record = CallRecord(
                external_call_id=f"LIVE-{int(asyncio.get_event_loop().time())}",
                source_vendor="live_websocket_chat",
                customer_phone="interactive_session",
                transcript=transcript,
                issue_flags=[], # Live assistant tracking fields
                overall_score=100.0,
                needs_discovery_score=10,
                product_knowledge_score=10,
                objection_handling_score=10,
                compliance_score=10,
                next_step_booking_score=10,
                status="processed"
            )
            db.add(record)
        logger.info("Successfully persisted live chat transcript history to PostgreSQL storage layer.")
    except Exception as db_err:
        logger.error(f"Failed to cache tracking parameters inside database matrix: {str(db_err)}")
