import asyncio
import logging
from dotenv import load_dotenv
from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
    AgentSession,
    Agent,
    RoomInputOptions,
)
from livekit.plugins import deepgram, silero
from Bank_LLM import BankLLM
from Scraper import build_dataset

load_dotenv()
logger = logging.getLogger("armenian-bank-agent")


class BankAgent(Agent):
    def __init__(self, bank_context: str):
        super().__init__(instructions=build_system_prompt(bank_context))

    async def on_enter(self):
        await self.session.say(
            "Barev dzez. Yes haykakan bankeri virtual ognakannem. "
            "Karog em pataskhanem varkeri, avandneri yev mashnachyugheri masin.",
            allow_interruptions=True,
        )


async def entrypoint(ctx: JobContext):
    data = build_dataset()
    full_context = "\n".join(
        f"=== {d['bank']} | {d['category'].upper()} ===\n{d['text']}" for d in data
    )
    logger.info(f"Loaded {len(data)} bank data sources.")

    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=deepgram.STT(
            model="nova-2-general",
            language="en-US",
        ),
        llm=BankLLM(bank_context=full_context),
        tts=deepgram.TTS(
            model="aura-asteria-en",
        ),
        allow_interruptions=False,
    )

    await session.start(
        room=ctx.room,
        agent=BankAgent(bank_context=full_context),
        room_input_options=RoomInputOptions(),
    )

    await asyncio.Event().wait()


def build_system_prompt(bank_context: str) -> str:
    return f"""You are a virtual assistant for Armenian banks.
RULES: Answer ONLY about Loans, Deposits, and Branch locations.
Use ONLY the data provided below. Answer in Armenian (հայերեն).
BANK DATA:
{bank_context}"""


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))