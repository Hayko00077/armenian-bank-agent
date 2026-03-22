from __future__ import annotations
import os
import uuid
import logging
from google import genai
from google.genai import types as genai_types
from livekit.agents import llm as lk_llm

logger = logging.getLogger("bank-llm")

class BankLLM(lk_llm.LLM):
    def __init__(self, *, bank_context, model="gemini-flash-latest", api_key=None):
        super().__init__()
        self._bank_context = bank_context
        self._model = model
        self._client = genai.Client(api_key=api_key or os.environ["GEMINI_API_KEY"])

    def chat(self, *, chat_ctx, tools=None, conn_options=None, **kwargs) -> lk_llm.LLMStream:
        return BankLLMStream(
            llm=self,
            chat_ctx=chat_ctx,
            tools=tools or [],
            conn_options=conn_options,
            bank_context=self._bank_context,
            client=self._client,
            model=self._model,
        )

class BankLLMStream(lk_llm.LLMStream):
    def __init__(self, *, llm, chat_ctx, tools, conn_options, bank_context, client, model):
        super().__init__(llm=llm, chat_ctx=chat_ctx, tools=tools, conn_options=conn_options)
        self._bank_context = bank_context
        self._client = client
        self._model = model

    async def _run(self) -> None:
        user_text = ""
        messages = self._chat_ctx.messages()
        for m in reversed(list(messages)):
            role = m.role if isinstance(m.role, str) else m.role.value
            if role == "user":
                if isinstance(m.content, str):
                    user_text = m.content
                elif isinstance(m.content, list):
                    for c in m.content:
                        if hasattr(c, 'text'):
                            user_text += c.text
                        elif isinstance(c, str):
                            user_text += c
                break

        if not user_text:
            return

        prompt = f"""Դու հայկական բանկերի վիրտուալ օգնական ես։
Պատասխանիր ՄԻԱՅՆ Վarkeqi, Avandneri ev Mashnachyugheri masin.
Ogtagortsir BACARARAPES storev bervatd tvyalnere. Pataskhani hayerenv, karch.
BANKAYINN TVYALNNER:
{self._bank_context}
HARC: {user_text}
PATASKHANN:"""

        try:
            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents=prompt,
                config=genai_types.GenerateContentConfig(max_output_tokens=512, temperature=0.2),
            )
            text = response.text.strip() if response.text else "Nerologyun, sxal texi unecav:"
            self._event_ch.send_nowait(lk_llm.ChatChunk(
                id=str(uuid.uuid4()),
                delta=lk_llm.ChoiceDelta(role="assistant", content=text),
            ))
        except Exception as e:
            logger.error(f"Gemini error: {e}")
            self._event_ch.send_nowait(lk_llm.ChatChunk(
                id=str(uuid.uuid4()),
                delta=lk_llm.ChoiceDelta(role="assistant", content="Nerologyun, sxal texi unecav:"),
            ))
